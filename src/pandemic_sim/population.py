"""Place agents inside Turkish provinces in proportion to population."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

from .config import PROVINCE_MAP, PROVINCE_POPULATION


def load_provinces(path: Path = PROVINCE_MAP) -> dict[int, shapely.Geometry]:
    """Province borders keyed by licence plate code (1 to 81)."""
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    return {f["properties"]["number"]: shapely.make_valid(shape(f["geometry"])) for f in features}


def load_populations(path: Path = PROVINCE_POPULATION) -> pd.Series:
    return pd.read_csv(path).set_index("plate_code")["population"]


def allocate(total: int, weights: pd.Series) -> pd.Series:
    """Split `total` agents by weight (largest remainder), so the parts add up exactly."""
    exact = total * weights / weights.sum()
    counts = exact.astype(int)
    leftover = total - int(counts.sum())
    counts[(exact - counts).nlargest(leftover).index] += 1
    return counts


def random_points(area: shapely.Geometry, count: int, rng: np.random.Generator) -> np.ndarray:
    """Uniform points inside `area`, by rejection sampling. Shape: (count, 2)."""
    shapely.prepare(area)
    min_x, min_y, max_x, max_y = area.bounds
    points = np.empty((0, 2))
    while len(points) < count:
        batch = rng.uniform((min_x, min_y), (max_x, max_y), size=(4 * count + 16, 2))
        points = np.vstack([points, batch[shapely.contains_xy(area, batch)]])
    return points[:count]


def place_agents(
    count: int, provinces: dict[int, shapely.Geometry], rng: np.random.Generator
) -> np.ndarray:
    counts = allocate(count, load_populations())
    return np.vstack([random_points(provinces[code], n, rng) for code, n in counts.items()])
