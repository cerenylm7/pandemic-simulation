# COVID-19 risk model and outbreak simulation

[![CI](https://github.com/cerenylm7/pandemic-simulation/actions/workflows/ci.yml/badge.svg)](https://github.com/cerenylm7/pandemic-simulation/actions/workflows/ci.yml)

A CatBoost model estimates the risk of death for 4,711 hospitalised COVID-19 patients. SHAP and
LIME explain each estimate. The risks then feed an agent-based outbreak simulation on the map of
Turkey, served by a FastAPI backend to a Flutter app.

> **For education only. Do not use it for medical decisions.** The simulation is an illustration,
> not a forecast.

<p align="center">
  <img src="docs/demo.gif" width="300" alt="Recording of the Android app: dataset numbers, a 30-day simulation on the map of Turkey, and a LIME explanation for one patient">
</p>
<p align="center"><sub>Recorded from the app on an Android emulator with <a href="scripts/record_demo.py"><code>scripts/record_demo.py</code></a>. The caption shows the real elapsed time.</sub></p>

## Results

5-fold cross-validation, repeated twice, on 4,711 patients (1,148 deaths). Higher AUC is better;
lower Brier score means more accurate probabilities.

| Model | AUC | Brier | Mean predicted risk (observed: 24.4%) |
|---|---|---|---|
| Logistic regression, age only | 0.702 | 0.168 | 24.4% |
| Logistic regression, severity score only | 0.776 | 0.149 | 24.4% |
| CatBoost, original recipe of this project | 0.791 | 0.189 | 44.7% |
| Logistic regression, original yes/no features | 0.816 | 0.133 | 24.4% |
| Logistic regression, measured values | 0.834 | 0.126 | 24.4% |
| **CatBoost, measured values (current model)** | **0.863** (95% CI 0.850 to 0.876) | **0.117** | 24.1% |

**On later patients the AUC is 0.80.** That is what the model scores when it is trained on the
first three weeks of admissions and tested on the next three. It is the more realistic number.

### What was wrong with the first version

This started as a graduation project that reported an AUC of 0.819. Measured properly, it was worse:

- **The test set leaked into training.** Early stopping picked the best tree count on the test set.
  Without that, the same recipe scores 0.791, *below* a plain logistic regression.
- **The probabilities were too high.** Class weights pushed the mean predicted risk to 45%, while
  24% of patients died.
- **Information was thrown away.** The model saw flags such as "blood pressure below 70: yes/no".
  Using the measured values helped both kinds of model.

<p align="center"><img src="reports/figures/calibration.png" width="480" alt="Calibration chart. The original recipe predicts far more risk than observed. The current model stays close to the diagonal."></p>

Full numbers: [`reports/model_evaluation.json`](reports/model_evaluation.json).

### How far can the simulation be trusted?

The same seed always gives the same run. A different seed changes the picture a lot: with default
settings, between 52% and 88% of agents were infected across 10 seeds. Contact radius and the
number of first cases matter even more. **A single run says very little.**

<p align="center"><img src="reports/figures/sensitivity.png" width="720" alt="Range of infections and deaths over ten seeds for each changed setting"></p>

The first version needed 13.5 minutes for one run and produced a 155 MB page. It now takes about
4 seconds and 8 MB on the same laptop. The model is called once instead of once per person,
neighbours are found with a k-d tree, and the map is drawn once instead of 300 times.

## How it works

```mermaid
flowchart LR
    K[(Kaggle dataset)] --> F[Features<br/>data.py]
    F --> M[CatBoost risk model<br/>risk_model.py]
    F --> E[Cross-validation<br/>evaluate.py]
    M --> X[SHAP and LIME<br/>explain.py]
    M --> S[Agent-based simulation<br/>simulation.py]
    P[(Province map and<br/>populations)] --> S
    S --> V[Sensitivity analysis<br/>sensitivity.py]
    X --> A[FastAPI<br/>api.py]
    S --> A
    A --> U[Flutter app<br/>app/]
```

**Simulation rules.** Each agent is one patient record, placed in a province in proportion to its
population. Ten times a day every agent takes a step. A healthy agent within 0.2 degrees
(about 20 km) of a sick one is infected with probability 0.02 per contact and step. After 10 to 20
days a sick agent recovers and stays immune, or dies with probability *model risk × 0.15*. The
factor is there because the model predicts death *given* hospital admission, and most infected
people are never admitted. All settings live in
[`config.py`](src/pandemic_sim/config.py).

## Run it

You need [uv](https://docs.astral.sh/uv/). One command installs the locked dependencies, downloads
the dataset (1.8 MB, checked against a SHA-256) and starts the API:

```
uv run pandemic-sim serve
```

Open <http://127.0.0.1:8000/docs> to try it in the browser. For the app, start an Android emulator
and, with [Flutter](https://docs.flutter.dev/get-started/install) installed:

```
cd app
flutter run
```

| Command | What it does |
|---|---|
| `uv run pandemic-sim simulate --seed 7` | One run, written to `outputs/simulation.html` |
| `uv run pandemic-sim evaluate` | Reproduces the results table (about 1 minute) |
| `uv run pandemic-sim sensitivity` | Reproduces the seed and settings analysis (about 2 minutes) |
| `uv run pandemic-sim train` | Retrains the model on all patients |
| `uv run pytest` | Tests; they also run without the dataset |

## Limits

- **One hospital system, six weeks, spring 2020.** The patients are from New York. Nothing here
  shows that the model works elsewhere, or after vaccines and new variants.
- **The simulated people are hospital patients.** They are older and sicker than the population of
  Turkey, so the number of deaths has no real-world meaning.
- **The simulation settings are assumptions,** not values fitted to an outbreak. There is no
  incubation period, no travel, no hospital capacity and no protective measures.
- **Blood pressure carries much of the signal.** Without it the AUC falls to 0.828. The source
  describes the values as taken on admission, which I could not check independently.
- **Missing labs are informative.** Whether a test was ordered depends on how ill the patient
  looked, and the model can use that.
- **LIME sees medians where a lab is missing,** so its picture can differ from SHAP's.
- **Model settings were not tuned.** One small configuration was chosen up front.
- **The app was tested on an Android emulator only.**

## Data and licence

The code is under the [MIT licence](LICENSE). The patient data is **not** included: it is a
[Kaggle dataset](https://www.kaggle.com/datasets/harshwalia/mortality-risk-clinincal-data-of-covid19-patients)
under CC BY 4.0, based on Altschul et al., *Scientific Reports* 10, 16726 (2020). The province map
is Apache-2.0. Details and known gaps are in [`data/README.md`](data/README.md).
