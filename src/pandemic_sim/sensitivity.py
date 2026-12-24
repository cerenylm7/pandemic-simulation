"""How much do the results depend on the seed and on each assumption?

One setting is changed at a time and every setting is run with the same set of seeds.
"""

from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from .config import REPORT_DIR, SimulationConfig
from .simulation import Simulation

SEEDS = tuple(range(10))
VARIATIONS: dict[str, list[tuple[str, dict]]] = {
    "Transmission probability": [
        ("0.01", {"transmission_prob": 0.01}),
        ("0.04", {"transmission_prob": 0.04}),
    ],
    "Contact radius (degrees)": [
        ("0.1", {"contact_radius": 0.1}),
        ("0.3", {"contact_radius": 0.3}),
    ],
    "Sick period (days)": [
        ("5-10", {"min_sick_days": 5, "max_sick_days": 10}),
        ("15-25", {"min_sick_days": 15, "max_sick_days": 25}),
    ],
    "Initially infected": [
        ("1", {"initial_infected": 1}),
        ("20", {"initial_infected": 20}),
    ],
    "Hospitalised share": [
        ("0.05", {"hospitalised_share": 0.05}),
        ("0.30", {"hospitalised_share": 0.30}),
    ],
}


def _run(job: tuple[np.ndarray, SimulationConfig]) -> tuple[float, int]:
    risks, config = job
    summary = Simulation(risks, config).run().summary
    return summary["ever_infected_share"], summary["dead"]


def _spread(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": round(float(values.mean()), 4),
        "min": round(float(values.min()), 4),
        "max": round(float(values.max()), 4),
    }


def analyse(
    risks: np.ndarray,
    base: SimulationConfig | None = None,
    seeds: tuple[int, ...] = SEEDS,
    workers: int | None = None,
) -> dict:
    base = base or SimulationConfig()
    settings = [("Default settings", "", {})]
    settings += [(name, label, change) for name, v in VARIATIONS.items() for label, change in v]
    jobs = [
        (risks, replace(base, seed=seed, **change)) for _, _, change in settings for seed in seeds
    ]
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) // 2)) as pool:
        outcomes = np.array(list(pool.map(_run, jobs))).reshape(len(settings), len(seeds), 2)
    return {
        "seeds": list(seeds),
        "days": base.days,
        "settings": [
            {
                "setting": name,
                "value": label,
                "ever_infected_share": _spread(outcome[:, 0]),
                "deaths": _spread(outcome[:, 1]),
            }
            for (name, label, _), outcome in zip(settings, outcomes, strict=True)
        ],
    }


def plot(report: dict, path: Path) -> None:
    from matplotlib.figure import Figure

    rows = report["settings"][::-1]
    names = [f"{r['setting']} {r['value']}".strip() for r in rows]
    figure = Figure(figsize=(9, 5), layout="constrained")
    panels = figure.subplots(1, 2, sharey=True)
    for axes, key, title, factor in (
        (panels[0], "ever_infected_share", "Ever infected (% of agents)", 100),
        (panels[1], "deaths", "Deaths", 1),
    ):
        default = rows[-1][key]
        axes.axvspan(default["min"] * factor, default["max"] * factor, color="#DDDDDD")
        for y, row in enumerate(rows):
            low, mean, high = (row[key][k] * factor for k in ("min", "mean", "max"))
            axes.plot([low, high], [y, y], color="#0072B2", linewidth=2)
            axes.plot(mean, y, "o", color="#0072B2")
        axes.set_title(title, fontsize=11)
        axes.set_xlim(left=0)
        axes.spines[["top", "right"]].set_visible(False)
    panels[0].set_yticks(range(len(names)), names)
    figure.suptitle(
        f"Mean and range over {len(report['seeds'])} seeds after {report['days']} days. "
        "Grey: range with default settings.",
        fontsize=10,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150)


def run(risks: np.ndarray, report_dir: Path = REPORT_DIR) -> dict:
    report = analyse(risks)
    report_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, indent=2) + "\n"
    (report_dir / "sensitivity.json").write_text(text, encoding="utf-8")
    plot(report, report_dir / "figures" / "sensitivity.png")
    return report
