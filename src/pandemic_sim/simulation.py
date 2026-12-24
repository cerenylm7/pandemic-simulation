"""Agent-based outbreak simulation.

Each agent is one patient record placed on the map of Turkey. Agents walk, infect others
nearby, and after some days either recover or die. State is kept in arrays, one entry per
agent, so a step costs milliseconds.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree

from .config import SimulationConfig
from .population import load_provinces, place_agents


class State(IntEnum):
    HEALTHY = 0
    SICK = 1
    RECOVERED = 2
    DEAD = 3


STATE_NAMES = [state.name.lower() for state in State]


@dataclass
class SimulationResult:
    config: SimulationConfig
    history: pd.DataFrame  # one row per snapshot: day and the number of agents in each state
    positions: np.ndarray  # (snapshots, agents, 2) as longitude, latitude
    states: np.ndarray  # (snapshots, agents)

    @property
    def summary(self) -> dict[str, int | float]:
        last = self.history.iloc[-1]
        total = self.states.shape[1]
        infected = total - int(last["healthy"])
        return {
            "agents": total,
            "days": self.config.days,
            "seed": self.config.seed,
            **{name: int(last[name]) for name in STATE_NAMES},
            "ever_infected_share": round(infected / total, 4),
            "peak_sick": int(self.history["sick"].max()),
        }


class Simulation:
    def __init__(self, risks: np.ndarray, config: SimulationConfig | None = None) -> None:
        self.config = config = config or SimulationConfig()
        self.rng = np.random.default_rng(config.seed)
        provinces = load_provinces()
        self.country = shapely.union_all(list(provinces.values()))
        shapely.prepare(self.country)

        count = min(config.population or len(risks), len(risks))
        if config.initial_infected > count:
            raise ValueError("initial_infected is larger than the population")
        # Patients are drawn at random, so file order does not decide who lives where.
        self.risk = self.rng.permutation(np.asarray(risks, dtype=float))[:count]
        self.position = place_agents(count, provinces, self.rng)
        self.heading = self.rng.uniform(0, 2 * np.pi, count)
        self.speed = self.rng.uniform(config.min_speed, config.max_speed, count)
        self.state = np.full(count, State.HEALTHY, dtype=np.uint8)
        # Counted in steps, not in fractions of a day, to avoid rounding drift.
        self.steps_left = config.steps_per_day * self.rng.integers(
            config.min_sick_days, config.max_sick_days, count, endpoint=True
        )
        first = self.rng.choice(count, config.initial_infected, replace=False)
        self.state[first] = State.SICK

    def step(self) -> None:
        self._move()
        self._progress()
        self._infect()

    def _move(self) -> None:
        alive = np.flatnonzero(self.state != State.DEAD)
        turn = self.rng.random(len(alive)) < 0.02
        self.heading[alive[turn]] += self.rng.uniform(-0.2, 0.2, turn.sum())
        heading = self.heading[alive]
        direction = np.column_stack([np.cos(heading), np.sin(heading)])
        target = self.position[alive] + self.speed[alive, None] * direction
        inside = shapely.contains_xy(self.country, target)
        self.position[alive[inside]] = target[inside]
        # At the border: stay, and leave in a new random direction next step.
        self.heading[alive[~inside]] = self.rng.uniform(0, 2 * np.pi, (~inside).sum())

    def _progress(self) -> None:
        sick = np.flatnonzero(self.state == State.SICK)
        self.steps_left[sick] -= 1
        done = sick[self.steps_left[sick] <= 0]
        dies = self.rng.random(len(done)) < self.risk[done] * self.config.hospitalised_share
        self.state[done] = np.where(dies, State.DEAD, State.RECOVERED)

    def _infect(self) -> None:
        sick = np.flatnonzero(self.state == State.SICK)
        healthy = np.flatnonzero(self.state == State.HEALTHY)
        if not len(sick) or not len(healthy):
            return
        contacts = cKDTree(self.position[sick]).query_ball_point(
            self.position[healthy], self.config.contact_radius, return_length=True
        )
        escape = (1 - self.config.transmission_prob) ** contacts
        self.state[healthy[self.rng.random(len(healthy)) >= escape]] = State.SICK

    def run(self) -> SimulationResult:
        config = self.config
        snapshots = {
            round(i * config.steps_per_day / config.frames_per_day)
            for i in range(config.days * config.frames_per_day + 1)
        }
        rows, positions, states = [], [], []
        for step in range(config.days * config.steps_per_day + 1):
            if step:
                self.step()
            if step in snapshots:
                counts = np.bincount(self.state, minlength=len(State)).tolist()
                rows.append(
                    {
                        "day": step / config.steps_per_day,
                        **dict(zip(STATE_NAMES, counts, strict=True)),
                    }
                )
                positions.append(self.position.astype(np.float32))
                states.append(self.state.copy())
        return SimulationResult(config, pd.DataFrame(rows), np.stack(positions), np.stack(states))
