# Data

| File | What it is | Source and licence |
|---|---|---|
| `raw/covid_mortality.xlsx` | 4,711 hospital admissions, not in this repository | [Kaggle, uploaded by Harsh Walia](https://www.kaggle.com/datasets/harshwalia/mortality-risk-clinincal-data-of-covid19-patients), CC BY 4.0. `uv run pandemic-sim data` downloads it and checks its SHA-256. |
| `turkey_provinces.geojson` | Borders of the 81 provinces | `tr-cities.json` from [alpers/Turkey-Maps-GeoJSON](https://github.com/alpers/Turkey-Maps-GeoJSON), Apache-2.0, unchanged |
| `province_populations.csv` | Population per province | **Origin not recorded.** Several values are rounded. They only decide how many agents each province gets; do not reuse them as official figures. |

## About the patients

The admissions come from one hospital system in New York City during a six-week period in 2020.
`Derivation cohort` is 1 for the first three weeks and 0 for the next three.
The study behind the data is Altschul et al., *A novel severity score to predict inpatient
mortality in COVID-19 patients*, Scientific Reports 10, 16726 (2020),
[doi:10.1038/s41598-020-73962-9](https://doi.org/10.1038/s41598-020-73962-9).

The file has no names, but it holds the exact age of patients older than 89. That is one reason
it is downloaded instead of being committed here.
