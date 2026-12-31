"""Feature engineering: turn the raw daily extract into an analysis-ready frame."""

from __future__ import annotations

import numpy as np
import pandas as pd

from wfm.config import CONFIG, Config
from wfm.erlang import agents_required, implied_agents

RAW_COLUMNS = {
    "Index": "day_index",
    "incoming_calls": "incoming_calls",
    "answered_calls": "answered_calls",
    "answer_rate": "answer_rate",
    "abandoned_calls": "abandoned_calls",
    "service_level_20s": "service_level",
    "answer_speed_avg": "answer_speed_sec",
    "talk_duration_avg": "talk_duration_sec",
    "waiting_time_avg": "waiting_time_sec",
}

PERCENT_COLUMNS = ("answer_rate", "service_level")


def _duration_to_seconds(value) -> float:
    """Parse ``H:MM:SS`` / ``MM:SS`` durations into seconds."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    parts = str(value).strip().split(":")
    if len(parts) == 1:
        return float(parts[0])
    seconds = 0.0
    for part in parts:
        seconds = seconds * 60 + float(part)
    return seconds


def load_raw(path) -> pd.DataFrame:
    """Read the semicolon or comma separated extract and normalise column names."""
    frame = pd.read_csv(path, sep=None, engine="python")
    frame = frame.rename(columns=RAW_COLUMNS)
    missing = set(RAW_COLUMNS.values()) - set(frame.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    for column in ("answer_speed_sec", "talk_duration_sec", "waiting_time_sec"):
        frame[column] = frame[column].map(_duration_to_seconds)
    for column in PERCENT_COLUMNS:
        if not pd.api.types.is_numeric_dtype(frame[column]):
            frame[column] = frame[column].astype(str).str.rstrip("%").astype(float) / 100.0
    ordered = list(RAW_COLUMNS.values())
    return frame[ordered]


def sla_category(service_level: pd.Series) -> pd.Series:
    """Contract-style banding, aligned with the 80/20 target."""
    return pd.cut(
        service_level,
        bins=[-0.001, 0.70, 0.80, 0.90, 1.001],
        labels=["Breach (<70%)", "At risk (70-80%)", "On target (80-90%)", "Excellent (90%+)"],
    ).astype(str)


def enrich(frame: pd.DataFrame, config: Config = CONFIG) -> pd.DataFrame:
    """Add every derived KPI used downstream by SQL marts, reports and the app."""
    df = frame.copy().sort_values("day_index").reset_index(drop=True)
    df["abandonment_rate"] = df["abandoned_calls"] / df["incoming_calls"]
    df["handle_time_sec"] = df["talk_duration_sec"]
    df["sla_category"] = sla_category(df["service_level"])
    df["sla_gap"] = config.sla_target - df["service_level"]
    df["sla_met"] = df["service_level"] >= config.sla_target
    df["sla_rolling_7d"] = df["service_level"].rolling(7, min_periods=1).mean()
    df["sla_rolling_30d"] = df["service_level"].rolling(30, min_periods=1).mean()
    df["calls_rolling_7d"] = df["incoming_calls"].rolling(7, min_periods=1).mean()

    df["offered_load_erlangs"] = (
        df["incoming_calls"] * df["handle_time_sec"] / config.operating_seconds
    )
    df["agent_hours_required"] = df["incoming_calls"] * df["handle_time_sec"] / 3600.0
    df["workload_index"] = df["incoming_calls"] * (
        df["handle_time_sec"] + df["waiting_time_sec"]
    ) / 3600.0
    df["volume_index"] = df["incoming_calls"] / df["incoming_calls"].mean()

    df["required_agents"] = [
        agents_required(load, hts, config.sla_target, config.sla_threshold_sec)
        for load, hts in zip(df["offered_load_erlangs"], df["handle_time_sec"])
    ]
    df["implied_agents"] = [
        implied_agents(sl, load, hts, config.sla_threshold_sec)
        for sl, load, hts in zip(
            df["service_level"], df["offered_load_erlangs"], df["handle_time_sec"]
        )
    ]
    df["staffing_gap"] = df["required_agents"] - df["implied_agents"]
    df["occupancy"] = np.where(
        df["implied_agents"] > 0,
        df["offered_load_erlangs"] / df["implied_agents"].replace(0, np.nan),
        np.nan,
    )
    df["calls_per_agent_hour"] = np.where(
        df["implied_agents"] > 0,
        df["answered_calls"] / (df["implied_agents"] * config.operating_hours),
        np.nan,
    )
    return df
