from __future__ import annotations

import json

from pandemic_sim import config, evaluate


def test_readme_numbers_match_the_reports():
    readme = (config.ROOT / "README.md").read_text("utf-8")
    model = json.loads((config.REPORT_DIR / "model_evaluation.json").read_text("utf-8"))
    without_pressure = "CatBoost, raw values without blood pressure"
    for name, scores in model["cross_validation"].items():
        assert f"{scores['auc']:.3f}" in readme, name
        if name != without_pressure:
            assert f"{scores['brier']:.3f}" in readme, name
    low, high = model["final_auc_95ci"]
    assert f"95% CI {low:.3f} to {high:.3f}" in readme
    later = model["train_on_first_3_weeks_test_on_next_3"][evaluate.FINAL]
    assert f"On later patients the AUC is {later['auc']:.2f}" in readme

    default = json.loads((config.REPORT_DIR / "sensitivity.json").read_text("utf-8"))["settings"][0]
    share = default["ever_infected_share"]
    assert f"between {share['min']:.0%} and {share['max']:.0%} of agents" in readme
