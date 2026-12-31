"""Erlang queueing models: B, C and A (M/M/c+M with abandonment).

The original project estimated staffing with ``CEIL((talk + wait) / 1800)``,
which is dimensionally meaningless (seconds divided by seconds is not a head
count). These functions replace it with the standard workforce-management
mathematics used by real planning teams.
"""

from __future__ import annotations

import math

import numpy as np


def erlang_b(agents: int, load: float) -> float:
    """Blocking probability of an M/M/c/c loss system (Erlang B)."""
    if agents <= 0:
        return 1.0
    if load <= 0:
        return 0.0
    inverse = 1.0
    for k in range(1, agents + 1):
        inverse = 1.0 + inverse * k / load
    return 1.0 / inverse


def erlang_c(agents: int, load: float) -> float:
    """Probability an arriving call has to wait (Erlang C)."""
    if agents <= 0:
        return 1.0
    if load <= 0:
        return 0.0
    if load >= agents:
        return 1.0
    b = erlang_b(agents, load)
    return agents * b / (agents - load * (1.0 - b))


def service_level(agents: int, load: float, handle_time_sec: float,
                  threshold_sec: float) -> float:
    """P(wait < threshold) for an M/M/c queue."""
    if agents <= 0:
        return 0.0
    if load >= agents:
        return 0.0
    c = erlang_c(agents, load)
    return 1.0 - c * math.exp(-(agents - load) * threshold_sec / handle_time_sec)


def average_speed_of_answer(agents: int, load: float,
                            handle_time_sec: float) -> float:
    """Mean wait of queued calls in seconds (infinite for an unstable queue)."""
    if agents <= load:
        return math.inf
    return erlang_c(agents, load) * handle_time_sec / (agents - load)


def agents_required(load: float, handle_time_sec: float, target_sl: float,
                    threshold_sec: float, max_agents: int = 2000) -> int:
    """Smallest integer headcount reaching ``target_sl`` at ``threshold_sec``."""
    if load <= 0:
        return 0
    start = max(1, math.ceil(load) + 1)
    for agents in range(start, max_agents + 1):
        if service_level(agents, load, handle_time_sec, threshold_sec) >= target_sl:
            return agents
    return max_agents


def implied_agents(observed_sl: float, load: float, handle_time_sec: float,
                   threshold_sec: float, max_agents: int = 2000) -> float:
    """Headcount that would produce ``observed_sl`` under Erlang C.

    Used to reverse-engineer effective staffing from an observed service level
    when the dataset does not carry an agent-count column.
    """
    if observed_sl <= 0.0:
        return float(max(1, math.ceil(load)))
    observed_sl = min(observed_sl, 0.999)
    low, high = max(1, math.ceil(load) + 1), max_agents
    if service_level(high, load, handle_time_sec, threshold_sec) < observed_sl:
        return float(max_agents)
    while low < high:
        mid = (low + high) // 2
        if service_level(mid, load, handle_time_sec, threshold_sec) >= observed_sl:
            high = mid
        else:
            low = mid + 1
    return float(low)


def erlang_a(agents: int, load: float, abandonment_ratio: float,
             max_states: int = 4000) -> dict[str, float]:
    """Stationary metrics of an M/M/c+M queue with impatient customers.

    ``abandonment_ratio`` is theta/mu: the per-customer abandonment rate
    expressed in units of the service rate. Solved by level crossing:

        pi_n = pi_{n-1} * load / n                     for n <= c
        pi_n = pi_{n-1} * load / (c + (n-c)*theta/mu)  for n >  c
    """
    if agents <= 0:
        return {"p_wait": 1.0, "p_abandon": 1.0, "mean_queue": math.inf,
                "mean_wait_handle_times": math.inf}
    probs = [1.0]
    for n in range(1, agents + 1):
        probs.append(probs[-1] * load / n)
    n = agents
    while n < max_states:
        n += 1
        denominator = agents + (n - agents) * abandonment_ratio
        nxt = probs[-1] * load / denominator
        probs.append(nxt)
        if nxt < 1e-15:
            break
    total = sum(probs)
    probs = [p / total for p in probs]
    p_wait = sum(probs[agents:])
    mean_queue = sum((n - agents) * p for n, p in enumerate(probs) if n > agents)
    abandon_rate = sum((n - agents) * abandonment_ratio * p
                       for n, p in enumerate(probs) if n > agents)
    p_abandon = abandon_rate / load if load > 0 else 0.0
    mean_wait = mean_queue / load if load > 0 else 0.0
    return {"p_wait": p_wait, "p_abandon": p_abandon, "mean_queue": mean_queue,
            "mean_wait_handle_times": mean_wait}


def erlang_c_array(agents: int, load) -> np.ndarray:
    """Vectorised Erlang C over an array of offered loads."""
    load = np.asarray(load, dtype=float)
    safe = np.maximum(load, 1e-12)
    inverse = np.ones_like(safe)
    for k in range(1, agents + 1):
        inverse = 1.0 + inverse * k / safe
    b = 1.0 / inverse
    with np.errstate(divide="ignore", invalid="ignore"):
        c = agents * b / (agents - safe * (1.0 - b))
    c = np.where(load >= agents, 1.0, c)
    return np.where(load <= 0, 0.0, c)


def service_level_array(agents: int, load, handle_time_sec,
                        threshold_sec: float) -> np.ndarray:
    """Vectorised P(wait < threshold) for many days at once."""
    load = np.asarray(load, dtype=float)
    handle = np.maximum(np.asarray(handle_time_sec, dtype=float), 1e-9)
    c = erlang_c_array(agents, load)
    with np.errstate(over="ignore", invalid="ignore"):
        sl = 1.0 - c * np.exp(-(agents - load) * threshold_sec / handle)
    sl = np.where(load >= agents, 0.0, sl)
    return np.clip(np.where(load <= 0, 1.0, sl), 0.0, 1.0)
