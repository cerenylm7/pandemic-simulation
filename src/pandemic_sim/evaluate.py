"""Measure the risk model against simple baselines and against the original training recipe."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import REPORT_DIR
from .data import COMORBIDITIES, FIRST_WAVE, TARGET, build_features
from .risk_model import new_model

REPEATS = 2
FOLDS = 5
FINAL = "CatBoost, raw values (this project)"
ORIGINAL = "CatBoost, original recipe"
LOGIT_FLAGS = "Logistic regression, original features"
LOGIT_RAW = "Logistic regression, raw values"

# The 33 features of the first version: yes/no flags instead of the measured values.
ORIGINAL_FEATURES = [
    "Age", "Severity", *COMORBIDITIES,
    "O2 Sat < 94", "Temp > 38", "MAP < 70", "D-Dimer > 3", "PltsScore", "INR > 1.2", "BUN > 30",
    "CrtnScore", "Sodium < 139 or > 154", "Glucose <60 or > 500", "AST > 40", "ALT > 40",
    "WBC <1.8 or > 4.8", "Lymphocytes < 1", "IL6 > 150", "Ferritin > 300", "C-Reactive Prot > 10",
    "Troponin > 0.1",
]  # fmt: skip
AGE_BANDS = {"0-60": 45, ">60": 65, ">70": 75, ">80": 85}


class OriginalRecipe:
    """First version's settings: class weights and early stopping.

    The first version stopped on the *test* set. Here it stops on part of the training data.
    """

    def __init__(self) -> None:
        self.model = CatBoostClassifier(
            iterations=1000, learning_rate=0.05, depth=6, l2_leaf_reg=3, eval_metric="AUC",
            random_seed=42, early_stopping_rounds=50, auto_class_weights="Balanced",
            thread_count=4, verbose=False, allow_writing_files=False,
        )  # fmt: skip

    def fit(self, x: pd.DataFrame, y: np.ndarray, stop_on=None) -> OriginalRecipe:
        if stop_on is None:
            x, x_stop, y, y_stop = train_test_split(x, y, test_size=0.2, stratify=y, random_state=0)
            stop_on = (x_stop, y_stop)
        self.model.fit(x, y, eval_set=stop_on, use_best_model=True)
        return self

    def predict_proba(self, x: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(x)


def _logistic():
    return make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        StandardScaler(),
        LogisticRegression(max_iter=2000),
    )


def original_features(patients: pd.DataFrame) -> pd.DataFrame:
    features = patients[ORIGINAL_FEATURES].copy()
    features["Age"] = features["Age"].map(AGE_BANDS)
    return features.astype(float)


def candidates(patients: pd.DataFrame) -> dict[str, tuple[pd.DataFrame, Callable]]:
    raw, flags = build_features(patients), original_features(patients)
    return {
        "Logistic regression, age only": (raw[["Age"]], _logistic),
        "Logistic regression, severity score only": (flags[["Severity"]], _logistic),
        ORIGINAL: (flags, OriginalRecipe),
        LOGIT_FLAGS: (flags, _logistic),
        LOGIT_RAW: (raw, _logistic),
        "CatBoost, raw values without blood pressure": (
            raw.drop(columns="Mean arterial pressure"),
            new_model,
        ),
        FINAL: (raw, new_model),
    }


def calibration_error(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    """Mean gap between predicted and observed risk over equally sized groups."""
    groups = np.array_split(np.argsort(p, kind="stable"), bins)
    return float(sum(abs(y[g].mean() - p[g].mean()) * len(g) for g in groups) / len(y))


def score(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    return {
        "auc": float(roc_auc_score(y, p)),
        "pr_auc": float(average_precision_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
        "calibration_error": calibration_error(y, p),
        "mean_predicted": float(p.mean()),
        "observed": float(y.mean()),
    }


def _mean_score(y: np.ndarray, runs: np.ndarray) -> dict[str, float]:
    scores = [score(y, p) for p in runs]
    return {key: round(float(np.mean([s[key] for s in scores])), 4) for key in scores[0]}


def _bootstrap(y: np.ndarray, statistic: Callable, samples: int = 500) -> list[float]:
    rng = np.random.default_rng(0)
    draws = [statistic(rng.integers(0, len(y), len(y))) for _ in range(samples)]
    return [round(float(v), 4) for v in np.percentile(draws, [2.5, 97.5])]


def evaluate(patients: pd.DataFrame) -> tuple[dict, dict[str, np.ndarray]]:
    y = patients[TARGET].to_numpy()
    models = candidates(patients)
    predictions = {name: np.zeros((REPEATS, len(y))) for name in models}
    for repeat in range(REPEATS):
        splitter = StratifiedKFold(FOLDS, shuffle=True, random_state=repeat)
        for train_idx, test_idx in splitter.split(y, y):
            for name, (x, factory) in models.items():
                fitted = factory().fit(x.iloc[train_idx], y[train_idx])
                predictions[name][repeat, test_idx] = fitted.predict_proba(x.iloc[test_idx])[:, 1]

    first = patients[FIRST_WAVE].to_numpy() == 1
    later = {}
    for name, (x, factory) in models.items():
        fitted = factory().fit(x[first], y[first])
        later[name] = score(y[~first], fitted.predict_proba(x[~first])[:, 1])

    mean = {name: p.mean(axis=0) for name, p in predictions.items()}
    differences = {
        f"{FINAL} minus {other}": _bootstrap(
            y,
            lambda i, o=other: (
                roc_auc_score(y[i], mean[FINAL][i]) - roc_auc_score(y[i], mean[o][i])
            ),
        )
        for other in (ORIGINAL, LOGIT_FLAGS, LOGIT_RAW)
    }
    report = {
        "rows": len(y),
        "deaths": int(y.sum()),
        "features": models[FINAL][0].shape[1],
        "protocol": f"{FOLDS}-fold stratified cross-validation, repeated {REPEATS} times",
        "cross_validation": {name: _mean_score(y, p) for name, p in predictions.items()},
        "final_auc_95ci": _bootstrap(y, lambda i: roc_auc_score(y[i], mean[FINAL][i])),
        "auc_difference_95ci": differences,
        "train_on_first_3_weeks_test_on_next_3": {
            name: {key: round(value, 4) for key, value in s.items()} for name, s in later.items()
        },
        "originally_reported": _original_report(patients, y),
    }
    return report, {name: p[0] for name, p in predictions.items()}


def _original_report(patients: pd.DataFrame, y: np.ndarray) -> dict[str, float | str]:
    """Repeat the first version's measurement, which chose the stopping point on the test set."""
    x_train, x_test, y_train, y_test = train_test_split(
        original_features(patients), y, test_size=0.2, random_state=42, stratify=y
    )
    fitted = OriginalRecipe().fit(x_train, y_train, stop_on=(x_test, y_test))
    auc = roc_auc_score(y_test, fitted.predict_proba(x_test)[:, 1])
    return {"auc": round(float(auc), 4), "note": "optimistic: early stopping saw the test set"}


def plot_calibration(y: np.ndarray, predictions: dict[str, np.ndarray], path: Path) -> None:
    from matplotlib.figure import Figure

    figure = Figure(figsize=(6, 5), layout="constrained")
    axes = figure.subplots()
    axes.plot([0, 1], [0, 1], "--", color="#888888", linewidth=1, label="Perfect calibration")
    for name, color, marker in ((ORIGINAL, "#D55E00", "s"), (FINAL, "#0072B2", "o")):
        p = predictions[name]
        groups = np.array_split(np.argsort(p, kind="stable"), 10)
        axes.plot(
            [p[g].mean() for g in groups],
            [y[g].mean() for g in groups],
            marker=marker,
            color=color,
            label=name,
        )
    axes.set(
        xlabel="Predicted risk of death (mean per tenth of patients)",
        ylabel="Observed share who died",
        title="Predicted risk compared with what happened",
        xlim=(0, 1),
        ylim=(0, 1),
    )
    axes.legend(frameon=False)
    axes.spines[["top", "right"]].set_visible(False)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150)


def run(patients: pd.DataFrame, report_dir: Path = REPORT_DIR) -> dict:
    report, predictions = evaluate(patients)
    report_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, indent=2) + "\n"
    (report_dir / "model_evaluation.json").write_text(text, encoding="utf-8")
    plot_calibration(
        patients[TARGET].to_numpy(), predictions, report_dir / "figures" / "calibration.png"
    )
    return report
