"""Cost model: convert queueing outcomes into euros and find the optimum.

Staffing decisions are economic, not just operational. This module prices the
three levers a planning team actually trades off: agent hours, customer waiting
time and lost calls.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from wfm.config import CONFIG, Config
from wfm.erlang import average_speed_of_answer, erlang_a, service_level


def daily_cost(agents: int, load: float, handle_time_sec: float,
               calls: float, config: Config = CONFIG) -> dict[str, float]:
    """Expected daily cost of running ``agents`` seats against ``load`` Erlangs."""
    sl = service_level(agents, load, handle_time_sec, config.sla_threshold_sec)
    asa = average_speed_of_answer(agents, load, handle_time_sec)
    asa = 0.0 if not np.isfinite(asa) else asa
    abandonment_ratio = max(handle_time_sec, 1.0) / 60.0
    queue = erlang_a(agents, load, abandonment_ratio)
    abandoned = calls * min(max(queue["p_abandon"], 0.0), 1.0)
    answered = max(calls - abandoned, 0.0)

    staffing = agents * config.operating_hours * config.cost_per_agent_hour
    lost = abandoned * config.cost_per_abandonment
    waiting = answered * (asa / 60.0) * config.cost_per_waiting_minute
    return {
        "agents": agents,
        "service_level": sl,
        "asa_sec": asa,
        "predicted_abandonment_rate": min(max(queue["p_abandon"], 0.0), 1.0),
        "staffing_cost": staffing,
        "abandonment_cost": lost,
        "waiting_cost": waiting,
        "total_cost": staffing + lost + waiting,
    }


def cost_curve(load: float, handle_time_sec: float, calls: float,
               config: Config = CONFIG, span: int = 8) -> pd.DataFrame:
    """Cost of every headcount from the stability floor up to ``floor + span``."""
    floor = max(1, int(np.ceil(load)))
    rows = [daily_cost(agents, load, handle_time_sec, calls, config)
            for agents in range(floor, floor + span + 1)]
    frame = pd.DataFrame(rows)
    frame["cost_per_answered_call"] = frame["total_cost"] / max(calls, 1.0)
    frame["meets_sla"] = frame["service_level"] >= config.sla_target
    return frame


def optimal_agents(load: float, handle_time_sec: float, calls: float,
                   config: Config = CONFIG, span: int = 12) -> dict[str, float]:
    """Headcount minimising total cost, plus the cheapest SLA-compliant option."""
    curve = cost_curve(load, handle_time_sec, calls, config, span)
    cheapest = curve.loc[curve["total_cost"].idxmin()]
    compliant = curve[curve["meets_sla"]]
    best_compliant = compliant.loc[compliant["total_cost"].idxmin()] if len(compliant) else None
    return {
        "cost_optimal_agents": int(cheapest["agents"]),
        "cost_optimal_total": float(cheapest["total_cost"]),
        "sla_optimal_agents": int(best_compliant["agents"]) if best_compliant is not None else -1,
        "sla_optimal_total": float(best_compliant["total_cost"]) if best_compliant is not None else np.nan,
        "cost_of_sla_compliance": (
            float(best_compliant["total_cost"] - cheapest["total_cost"])
            if best_compliant is not None else np.nan
        ),
    }


def annualised_savings(frame: pd.DataFrame, config: Config = CONFIG) -> dict[str, float]:
    """Compare the observed implied headcount with the cost-optimal one."""
    savings = []
    for row in frame.itertuples():
        optimum = optimal_agents(row.offered_load_erlangs, row.handle_time_sec,
                                 row.incoming_calls, config)
        observed = daily_cost(int(round(row.implied_agents)), row.offered_load_erlangs,
                              row.handle_time_sec, row.incoming_calls, config)
        savings.append(observed["total_cost"] - optimum["cost_optimal_total"])
    series = pd.Series(savings)
    return {
        "mean_daily_delta": float(series.mean()),
        "annualised_delta": float(series.mean() * 250),
        "days_overspending": int((series > 0).sum()),
        "days_underspending": int((series < 0).sum()),
    }
