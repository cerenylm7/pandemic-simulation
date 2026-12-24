from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
import shapely

from pandemic_sim.config import SimulationConfig
from pandemic_sim.population import allocate, load_populations, load_provinces
from pandemic_sim.render import build_figure
from pandemic_sim.simulation import Simulation, State

SHORT = SimulationConfig(days=15, initial_infected=20)


@pytest.fixture(scope="module")
def result(risks):
    return Simulation(risks, SHORT).run()


def test_same_seed_gives_the_same_run(risks, result):
    again = Simulation(risks, SHORT).run()
    pd.testing.assert_frame_equal(result.history, again.history)
    np.testing.assert_array_equal(result.positions, again.positions)


def test_another_seed_gives_another_run(risks, result):
    other = Simulation(risks, replace(SHORT, seed=1)).run()
    assert not np.array_equal(result.positions, other.positions)


def test_nobody_appears_or_disappears(result):
    counts = result.history[["healthy", "sick", "recovered", "dead"]]
    assert (counts.sum(axis=1) == 500).all()
    assert counts["healthy"].is_monotonic_decreasing
    assert counts["dead"].is_monotonic_increasing


def test_nobody_recovers_before_the_shortest_sick_period(result):
    early = result.history[result.history["day"] < SHORT.min_sick_days]
    assert (early[["recovered", "dead"]] == 0).all().all()


def test_agents_stay_inside_the_country(result):
    country = shapely.union_all(list(load_provinces().values())).buffer(1e-4)
    assert shapely.contains_xy(country, result.positions[-1].astype(float)).all()


def test_no_transmission_means_no_new_cases(risks):
    summary = Simulation(risks, replace(SHORT, transmission_prob=0.0)).run().summary
    assert summary["ever_infected_share"] == pytest.approx(20 / 500)


def test_deaths_follow_the_model_risk(risks):
    config = replace(SHORT, initial_infected=500, days=20, hospitalised_share=1.0)
    assert Simulation(np.zeros(500), config).run().summary["dead"] == 0
    assert Simulation(np.ones(500), config).run().summary["dead"] == 500


def test_infection_probability_grows_with_contacts(risks):
    """Two sick neighbours: chance is 1 - (1 - p)^2 for every healthy agent."""
    simulation = Simulation(np.zeros(4000), SimulationConfig(transmission_prob=0.3))
    simulation.position[:] = (33.0, 39.0)
    simulation.state[:] = State.HEALTHY
    simulation.state[:2] = State.SICK
    simulation._infect()
    share = (simulation.state[2:] == State.SICK).mean()
    assert share == pytest.approx(1 - 0.7**2, abs=0.03)


def test_allocation_adds_up():
    counts = allocate(4711, load_populations())
    assert len(counts) == 81
    assert counts.sum() == 4711
    assert counts.idxmax() == 34  # Istanbul


@pytest.mark.parametrize(
    "bad", [{"days": 0}, {"transmission_prob": 1.5}, {"min_sick_days": 9, "max_sick_days": 3}]
)
def test_impossible_settings_are_rejected(bad):
    with pytest.raises(ValueError):
        SimulationConfig(**bad)


def test_frames_do_not_repeat_the_borders(result):
    figure = build_figure(result)
    assert len(figure.frames) == len(result.history)
    assert all(len(frame.data) == len(State) for frame in figure.frames)
