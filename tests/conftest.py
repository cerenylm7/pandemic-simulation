from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from pandemic_sim import data


@pytest.fixture(scope="session")
def patients() -> pd.DataFrame:
    """Made-up patients with the dataset's columns, so tests run without the real data."""
    rng = np.random.default_rng(0)
    n = 300
    frame = {column: rng.integers(0, 2, n) for column in data.COMORBIDITIES}
    frame |= {column: rng.uniform(1, 100, n) for column in data.MEASUREMENTS}
    frame["IL6"] = np.where(rng.random(n) < 0.5, 0, frame["IL6"])  # half not measured
    frame["Age.1"] = rng.integers(20, 95, n)
    frame[data.FIRST_WAVE] = np.repeat([1, 0], n // 2)
    frame[data.TARGET] = (rng.random(n) < frame["Age.1"] / 200).astype(int)
    return pd.DataFrame(frame)


@pytest.fixture(scope="session")
def risks() -> np.ndarray:
    return np.random.default_rng(1).uniform(0, 1, 500)


@pytest.fixture(scope="session")
def real_patients() -> pd.DataFrame:
    if not data.PATIENT_DATA.exists():
        pytest.skip("dataset not downloaded")
    return data.load_patients()
