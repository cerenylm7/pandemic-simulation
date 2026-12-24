from __future__ import annotations

import hashlib
import io
import json
import zipfile

import numpy as np
import pytest

from pandemic_sim import config, data, evaluate, risk_model


def test_unmeasured_labs_become_missing(patients):
    features = data.build_features(patients)
    assert list(features.columns) == data.FEATURES
    assert len(data.FEATURES) == 33
    assert (features["IL-6"].isna() == (patients["IL6"] == 0)).all()
    assert features["Age"].min() >= 20


def test_missing_column_is_an_error(patients):
    with pytest.raises(KeyError):
        data.build_features(patients.drop(columns="Procalcitonin"))


def _fake_download(monkeypatch, content: bytes) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("patients.xlsx", content)
    buffer.seek(0)
    monkeypatch.setattr(data.urllib.request, "urlopen", lambda *a, **k: buffer)


def test_download_checks_the_checksum(monkeypatch, tmp_path):
    target = tmp_path / "raw" / "patients.xlsx"
    _fake_download(monkeypatch, b"tampered")
    with pytest.raises(RuntimeError, match="Checksum"):
        data.download(target)
    assert not target.exists()

    monkeypatch.setattr(data, "DATA_SHA256", hashlib.sha256(b"good").hexdigest())
    _fake_download(monkeypatch, b"good")
    assert data.download(target).read_bytes() == b"good"


def test_committed_model_loads_and_predicts_probabilities(patients):
    risk = risk_model.predict_risk(risk_model.load_model(), data.build_features(patients))
    assert ((risk > 0) & (risk < 1)).all()


def test_calibration_error():
    y = np.array([0, 1] * 50)
    assert evaluate.calibration_error(y, np.full(100, 0.5)) == pytest.approx(0)
    assert evaluate.calibration_error(y, np.full(100, 0.9)) == pytest.approx(0.4)


def test_original_recipe_does_not_need_test_data(patients):
    features = data.build_features(patients)
    model = evaluate.OriginalRecipe().fit(features, patients[data.TARGET].to_numpy())
    assert model.predict_proba(features).shape == (len(patients), 2)


@pytest.mark.real_data
def test_dataset_has_the_documented_shape(real_patients):
    assert len(real_patients) == 4711
    assert real_patients[data.TARGET].sum() == 1148
    assert not real_patients.duplicated().any()


@pytest.mark.real_data
def test_later_weeks_result_matches_the_report(real_patients):
    x = data.build_features(real_patients)
    y = real_patients[data.TARGET].to_numpy()
    first = real_patients[data.FIRST_WAVE].to_numpy() == 1
    model = risk_model.new_model().fit(x[first], y[first])
    scores = evaluate.score(y[~first], risk_model.predict_risk(model, x[~first]))
    report = json.loads((config.REPORT_DIR / "model_evaluation.json").read_text("utf-8"))
    expected = report["train_on_first_3_weeks_test_on_next_3"][evaluate.FINAL]
    assert scores["auc"] == pytest.approx(expected["auc"], abs=0.005)
