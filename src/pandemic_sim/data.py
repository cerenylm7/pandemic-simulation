"""Download, load and clean the patient dataset."""

from __future__ import annotations

import hashlib
import io
import urllib.request
import warnings
import zipfile
from pathlib import Path

import pandas as pd

from .config import PATIENT_DATA

KAGGLE_PAGE = (
    "https://www.kaggle.com/datasets/harshwalia/mortality-risk-clinincal-data-of-covid19-patients"
)
KAGGLE_ZIP = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "harshwalia/mortality-risk-clinincal-data-of-covid19-patients"
)
DATA_SHA256 = "5ed2d629c4b0a3ce9cfe4c90cc99476f395a5aefac0572df88749518df1c92b0"

TARGET = "Death"
FIRST_WAVE = "Derivation cohort"  # 1: first three weeks, 0: next three weeks

COMORBIDITIES = [
    "MI", "PVD", "CHF", "CVD", "DEMENT", "COPD", "DM Complicated", "DM Simple",
    "Renal Disease", "All CNS", "Pure CNS", "Stroke", "Seizure",
]  # fmt: skip

# Dataset column -> readable name. In these columns 0 means "not measured".
MEASUREMENTS = {
    "OsSats": "Oxygen saturation",
    "Temp": "Temperature",
    "MAP": "Mean arterial pressure",
    "Ddimer": "D-dimer",
    "Plts": "Platelets",
    "INR": "INR",
    "BUN": "Blood urea nitrogen",
    "Creatinine": "Creatinine",
    "Sodium": "Sodium",
    "Glucose": "Glucose",
    "AST": "AST",
    "ALT": "ALT",
    "WBC": "White blood cells",
    "Lympho": "Lymphocytes",
    "IL6": "IL-6",
    "Ferritin": "Ferritin",
    "CrctProtein": "C-reactive protein",
    "Procalcitonin": "Procalcitonin",
    "Troponin": "Troponin",
}

FEATURES = ["Age", *MEASUREMENTS.values(), *COMORBIDITIES]


def download(path: Path = PATIENT_DATA) -> Path:
    """Fetch the dataset from Kaggle unless it is already there, and verify its checksum."""
    if path.exists():
        return path
    print(f"Downloading the patient dataset (CC BY 4.0) from {KAGGLE_PAGE}")
    with urllib.request.urlopen(KAGGLE_ZIP, timeout=60) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    content = archive.read(next(n for n in archive.namelist() if n.endswith(".xlsx")))
    if hashlib.sha256(content).hexdigest() != DATA_SHA256:
        raise RuntimeError(f"Checksum mismatch: the dataset at {KAGGLE_PAGE} has changed")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def load_patients(path: Path = PATIENT_DATA) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run `uv run pandemic-sim data` first.")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unknown extension")
        return pd.read_excel(path)


def build_features(patients: pd.DataFrame) -> pd.DataFrame:
    """Return the model input: raw admission values, with unmeasured labs as missing.

    Raises KeyError when a column is absent, so a misspelt name cannot be dropped silently.
    """
    labs = patients[list(MEASUREMENTS)].astype(float)
    labs = labs.mask(labs == 0).rename(columns=MEASUREMENTS)
    age = patients["Age.1"].astype(float).rename("Age")  # "Age" itself only holds bands
    return pd.concat([age, labs, patients[COMORBIDITIES].astype(float)], axis=1)[FEATURES]
