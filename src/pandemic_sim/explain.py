"""Explain the risk model with SHAP (all patients and one patient) and LIME (one patient)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from catboost import CatBoostClassifier
from lime.lime_tabular import LimeTabularExplainer

from .data import COMORBIDITIES, FEATURES
from .risk_model import predict_risk

DIED = 1  # class index: always explain the risk of death, whatever the predicted class is
RAISES, LOWERS = "#D55E00", "#0072B2"


class Explainer:
    def __init__(self, model: CatBoostClassifier, features: pd.DataFrame) -> None:
        self.model = model
        self.features = features[FEATURES]
        self.shap = shap.TreeExplainer(model)
        self.shap_values = self.shap.shap_values(self.features)
        # LIME cannot handle missing values, so it sees medians in their place.
        self.filled = self.features.fillna(self.features.median())
        self.lime = LimeTabularExplainer(
            self.filled.to_numpy(),
            feature_names=FEATURES,
            class_names=["survived", "died"],
            categorical_features=[FEATURES.index(name) for name in COMORBIDITIES],
            random_state=0,
        )

    def _check(self, index: int) -> None:
        if not 0 <= index < len(self.features):
            raise IndexError(f"patient index must be between 0 and {len(self.features) - 1}")

    def top_factors(self, index: int, count: int = 5) -> list[dict]:
        """The strongest SHAP contributions for one patient, in log-odds."""
        self._check(index)
        values = self.shap_values[index]
        order = np.argsort(-np.abs(values))[:count]
        row = self.features.iloc[index]
        return [
            {
                "feature": FEATURES[i],
                "value": None if pd.isna(row.iloc[i]) else float(row.iloc[i]),
                "contribution": round(float(values[i]), 4),
            }
            for i in order
        ]

    def write_global_plots(self, folder: Path) -> dict[str, str]:
        folder.mkdir(parents=True, exist_ok=True)
        files = {}
        for kind in ("bar", "dot"):
            name = f"shap_summary_{kind}.png"
            shap.summary_plot(
                self.shap_values, self.features, plot_type=kind, show=False, max_display=15
            )
            plt.tight_layout()
            plt.savefig(folder / name, dpi=150)
            plt.close("all")
            files[f"shap_summary_{kind}"] = name
        return files

    def lime_weights(self, index: int, count: int = 10):
        self._check(index)
        # A fresh random state per call: the same patient always gets the same answer.
        # LIME keeps its random state in three places.
        state = np.random.RandomState(index)
        for part in (self.lime, self.lime.base, self.lime.discretizer):
            part.random_state = state
        return self.lime.explain_instance(
            self.filled.iloc[index].to_numpy(),
            lambda x: self.model.predict_proba(pd.DataFrame(x, columns=FEATURES)),
            labels=(DIED,),
            num_features=count,
        )

    def write_patient(self, index: int, folder: Path) -> dict[str, str]:
        self._check(index)
        folder.mkdir(parents=True, exist_ok=True)
        files = {
            "shap_force_html": f"shap_force_{index}.html",
            "lime_html": f"lime_{index}.html",
            "lime_png": f"lime_{index}.png",
        }
        row = self.features.iloc[index]
        force = shap.force_plot(self.shap.expected_value, self.shap_values[index], row.round(2))
        shap.save_html(str(folder / files["shap_force_html"]), force)

        explanation = self.lime_weights(index)
        (folder / files["lime_html"]).write_text(
            explanation.as_html(labels=(DIED,)), encoding="utf-8"
        )
        labels, weights = zip(*explanation.as_list(label=DIED)[::-1], strict=True)
        figure, axes = plt.subplots(figsize=(9, 5), layout="constrained")
        axes.barh(labels, weights, color=[RAISES if w > 0 else LOWERS for w in weights])
        axes.axvline(0, color="black", linewidth=0.8)
        axes.set(
            title=f"LIME, patient {index}: orange raises the risk of death, blue lowers it",
            xlabel="Weight",
        )
        axes.spines[["top", "right"]].set_visible(False)
        figure.savefig(folder / files["lime_png"], dpi=150)
        plt.close(figure)
        return files

    def risk(self, index: int) -> float:
        self._check(index)
        return float(predict_risk(self.model, self.features.iloc[[index]])[0])
