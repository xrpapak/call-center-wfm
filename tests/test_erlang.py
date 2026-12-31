"""Reference tests for the queueing mathematics."""

import math

import numpy as np
import pytest

from wfm.erlang import (
    agents_required,
    average_speed_of_answer,
    erlang_a,
    erlang_b,
    erlang_c,
    erlang_c_array,
    implied_agents,
    service_level,
    service_level_array,
)


def test_erlang_b_single_server():
    assert erlang_b(1, 1.0) == pytest.approx(0.5)
    assert erlang_b(1, 2.0) == pytest.approx(2.0 / 3.0)


def test_erlang_c_matches_hand_computation():
    # C(10, 5) = 5.38228 / (143.6895 + 5.38228)
    assert erlang_c(10, 5.0) == pytest.approx(0.036105, abs=1e-6)


def test_erlang_c_is_one_when_overloaded():
    assert erlang_c(5, 5.0) == 1.0
    assert erlang_c(5, 9.0) == 1.0


def test_service_level_increases_with_headcount():
    values = [service_level(c, 5.0, 120.0, 20.0) for c in range(6, 20)]
    assert all(b > a for a, b in zip(values, values[1:]))


def test_service_level_zero_when_unstable():
    assert service_level(4, 5.0, 120.0, 20.0) == 0.0


def test_agents_required_is_the_smallest_compliant_headcount():
    agents = agents_required(5.0, 120.0, 0.80, 20.0)
    assert service_level(agents, 5.0, 120.0, 20.0) >= 0.80
    assert service_level(agents - 1, 5.0, 120.0, 20.0) < 0.80


def test_implied_agents_round_trips():
    for agents in (7, 8, 10):
        observed = service_level(agents, 6.0, 150.0, 20.0)
        assert observed < 0.999
        assert implied_agents(observed, 6.0, 150.0, 20.0) == pytest.approx(agents)


def test_implied_agents_falls_back_to_stability_floor():
    assert implied_agents(0.0, 6.0, 150.0, 20.0) == 6.0


def test_implied_agents_handles_perfect_service_level():
    assert implied_agents(1.0, 1.0, 150.0, 20.0) < 50


def test_average_speed_of_answer_is_infinite_when_unstable():
    assert math.isinf(average_speed_of_answer(3, 4.0, 120.0))


def test_erlang_a_reduces_to_erlang_c_without_abandonment():
    result = erlang_a(10, 5.0, 0.0)
    assert result["p_wait"] == pytest.approx(erlang_c(10, 5.0), abs=1e-9)


def test_erlang_a_abandonment_grows_with_load():
    low = erlang_a(10, 6.0, 2.0)["p_abandon"]
    high = erlang_a(10, 9.5, 2.0)["p_abandon"]
    assert high > low


def test_vectorised_matches_scalar():
    loads = np.array([0.5, 1.0, 3.0, 5.0, 7.0])
    vector = service_level_array(10, loads, 120.0, 20.0)
    scalar = [service_level(10, float(a), 120.0, 20.0) for a in loads]
    assert np.allclose(vector, scalar)


def test_vectorised_erlang_c_matches_scalar():
    loads = np.array([1.0, 2.5, 4.0])
    assert np.allclose(erlang_c_array(10, loads), [erlang_c(10, float(a)) for a in loads])
