"""Paths and simulation settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(os.environ.get("PANDEMIC_SIM_HOME", Path(__file__).resolve().parents[2]))

PATIENT_DATA = ROOT / "data" / "raw" / "covid_mortality.xlsx"
PROVINCE_MAP = ROOT / "data" / "turkey_provinces.geojson"
PROVINCE_POPULATION = ROOT / "data" / "province_populations.csv"
MODEL_FILE = ROOT / "models" / "risk_model.cbm"
OUTPUT_DIR = ROOT / "outputs"
REPORT_DIR = ROOT / "reports"


@dataclass(frozen=True)
class SimulationConfig:
    """Every assumption of the simulation in one place.

    These are illustrative values, not estimates fitted to a real outbreak.
    """

    seed: int = 42
    population: int | None = None  # None: one agent per patient record
    days: int = 30
    steps_per_day: int = 10
    initial_infected: int = 5
    contact_radius: float = 0.2  # degrees, roughly 20 km
    transmission_prob: float = 0.02  # per infectious contact, per step
    min_sick_days: int = 10
    max_sick_days: int = 20
    # The model predicts death *given hospital admission*. Not every infected agent
    # would be admitted, so the risk is scaled down by this share.
    hospitalised_share: float = 0.15
    min_speed: float = 0.005  # degrees per step
    max_speed: float = 0.01
    frames_per_day: int = 2  # how many snapshots are kept for the animation

    def __post_init__(self) -> None:
        if self.population is not None and self.population < 1:
            raise ValueError("population must be at least 1")
        if self.days < 1 or self.steps_per_day < 1 or self.initial_infected < 1:
            raise ValueError("days, steps_per_day and initial_infected must be at least 1")
        if not 1 <= self.frames_per_day <= self.steps_per_day:
            raise ValueError("frames_per_day must be between 1 and steps_per_day")
        if not 0 <= self.transmission_prob <= 1 or not 0 <= self.hospitalised_share <= 1:
            raise ValueError("probabilities must be between 0 and 1")
        if not 1 <= self.min_sick_days <= self.max_sick_days:
            raise ValueError("min_sick_days must be between 1 and max_sick_days")
