from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from pandemic_sim.api import create_app
from pandemic_sim.data import build_features
from pandemic_sim.explain import Explainer
from pandemic_sim.risk_model import load_model, predict_risk


@pytest.fixture(scope="module")
def client(patients, tmp_path_factory):
    with TestClient(create_app(patients, tmp_path_factory.mktemp("outputs"))) as client:
        yield client


@pytest.fixture(scope="module")
def explainer(patients):
    return Explainer(load_model(), build_features(patients))


def test_status_endpoints(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/files").json()["ok"] is True
    body = client.get("/analyze").json()
    assert body["total_rows"] == 300
    assert body["model_features"] == 33


def test_simulation_is_ready_when_the_call_returns(client):
    assert client.get("/simulation/html").status_code == 404
    first = client.post("/run_simulation?seed=3").json()
    assert first["summary"]["agents"] == 300
    page = client.get(first["url"])
    assert page.status_code == 200
    assert "plotly" in page.text
    assert client.post("/run_simulation?seed=3").json() == first


def test_explanation_files_exist_when_the_call_returns(client):
    body = client.post("/run_xai?patient_index=5").json()
    assert 0 < body["risk"] < 1
    assert len(body["top_factors"]) == 5
    assert len(body["files"]) == 5
    for path in body["files"].values():
        assert client.get(path).status_code == 200


def test_unknown_patient(client):
    assert client.post("/run_xai?patient_index=300").status_code == 404
    assert client.post("/run_xai?patient_index=-1").status_code == 422


def test_lime_works_on_both_sides_of_fifty_percent(explainer):
    """The first version crashed for every patient below 50% risk."""
    risk = predict_risk(explainer.model, explainer.filled)
    for index in (int(np.argmin(risk)), int(np.argmax(risk))):
        assert len(explainer.lime_weights(index).as_list(label=1)) == 10
    assert risk.min() < 0.5


def test_lime_is_repeatable(explainer):
    first = explainer.lime_weights(3).as_list(label=1)
    explainer.lime_weights(4)
    assert explainer.lime_weights(3).as_list(label=1) == first


def test_shap_values_add_up_to_the_prediction(explainer):
    total = explainer.shap.expected_value + explainer.shap_values.sum(axis=1)
    risk = predict_risk(explainer.model, explainer.features)
    np.testing.assert_allclose(1 / (1 + np.exp(-total)), risk, atol=1e-6)
