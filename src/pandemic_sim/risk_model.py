"""The CatBoost mortality risk model."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier

from .config import MODEL_FILE
from .data import FEATURES, TARGET, build_features

# Small, regularised trees with a fixed count: no test data is needed to decide when to stop.
# No class weights either, because they distort the predicted probabilities.
PARAMS = {
    "iterations": 300,
    "learning_rate": 0.04,
    "depth": 4,
    "l2_leaf_reg": 10,
    "random_seed": 0,
    "thread_count": 4,
    "verbose": False,
    "allow_writing_files": False,
}


def new_model() -> CatBoostClassifier:
    return CatBoostClassifier(**PARAMS)


def train(patients: pd.DataFrame, path: Path = MODEL_FILE) -> CatBoostClassifier:
    model = new_model().fit(build_features(patients), patients[TARGET])
    path.parent.mkdir(parents=True, exist_ok=True)
    model.save_model(str(path))
    return model


def load_model(path: Path = MODEL_FILE) -> CatBoostClassifier:
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run `uv run pandemic-sim train` first.")
    model = CatBoostClassifier()
    model.load_model(str(path))
    if model.feature_names_ != FEATURES:
        raise ValueError(f"{path} was trained on different features. Retrain it.")
    return model


def predict_risk(model: CatBoostClassifier, features: pd.DataFrame) -> np.ndarray:
    """Probability of in-hospital death for every row."""
    return model.predict_proba(features[FEATURES])[:, 1]
