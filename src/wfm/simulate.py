"""Scenario and Monte Carlo simulation for staffing decisions.

Replaces the original ``service_level + 0.05`` assumption, which asserted that
one extra agent is always worth exactly five SLA points regardless of load.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from wfm.config import CONFIG, Config
from wfm.cost import daily_cost
from wfm.erlang import service_level, service_level_array


def staffing_scenarios(load: float, handle_time_sec: float, calls: float,
                       base_agents: int, config: Config = CONFIG,
                       deltas: tuple[int, ...] = (-2, -1, 0, 1, 2, 3, 5, 10)) -> pd.DataFrame:
    """Service level and cost for a range of headcount deltas."""
    rows = []
    for delta in deltas:
        agents = max(1, base_agents + delta)
        cost = daily_cost(agents, load, handle_time_sec, calls, config)
        rows.append({
            "agent_delta": delta,
            "agents": agents,
            "service_level": cost["service_level"],
            "asa_sec": cost["asa_sec"],
            "abandonment_rate": cost["predicted_abandonment_rate"],
            "total_cost": cost["total_cost"],
            "meets_sla": cost["service_level"] >= config.sla_target,
        })
    return pd.DataFrame(rows)


def volume_scenarios(frame: pd.DataFrame, multipliers: tuple[float, ...] = (1.0, 1.1, 1.25, 1.5, 2.0),
                     config: Config = CONFIG) -> pd.DataFrame:
    """What happens to SLA if demand grows but headcount is frozen."""
    rows = []
    for multiplier in multipliers:
        sl_values, gaps = [], []
        for row in frame.itertuples():
            load = row.offered_load_erlangs * multiplier
            agents = int(round(row.implied_agents))
            sl_values.append(service_level(agents, load, row.handle_time_sec,
                                           config.sla_threshold_sec))
            gaps.append(max(0, int(np.ceil(load)) + 1 - agents))
        series = pd.Series(sl_values)
        rows.append({
            "volume_multiplier": multiplier,
            "mean_service_level": float(series.mean()),
            "p10_service_level": float(series.quantile(0.10)),
            "share_days_meeting_sla": float((series >= config.sla_target).mean()),
            "mean_agent_shortfall": float(np.mean(gaps)),
        })
    return pd.DataFrame(rows)


def monte_carlo_service_level(frame: pd.DataFrame, agents: int,
                              iterations: int | None = None,
                              config: Config = CONFIG) -> dict[str, float]:
    """Resample historical days to get the sampling distribution of SLA."""
    rng = np.random.default_rng(config.random_state)
    loads = frame["offered_load_erlangs"].to_numpy()
    handle = frame["handle_time_sec"].to_numpy()
    draws = rng.integers(0, len(loads), size=(iterations or config.bootstrap_iterations, len(loads)))
    simulated = service_level_array(agents, loads[draws], handle[draws],
                                    config.sla_threshold_sec)
    per_run = simulated.mean(axis=1)
    return {
        "agents": agents,
        "mean_service_level": float(per_run.mean()),
        "p05": float(np.quantile(per_run, 0.05)),
        "p50": float(np.quantile(per_run, 0.50)),
        "p95": float(np.quantile(per_run, 0.95)),
        "prob_meeting_sla": float((per_run >= config.sla_target).mean()),
    }
