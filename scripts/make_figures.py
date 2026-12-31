"""Render the README figures from the processed data.

Every PNG is produced from the same parquet the pipeline writes, so a figure can
never drift from the numbers quoted in the README.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from wfm.config import CONFIG, DATA_PROCESSED, FIGURES, REPORTS

plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 130,
    "font.size": 9,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.autolayout": True,
})

NAVY = "#1f3b73"
TEAL = "#2a9d8f"
AMBER = "#e9a13b"
RED = "#c1443c"
GREY = "#8d99ae"


def _save(figure, name: str) -> Path:
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    figure.savefig(path, bbox_inches="tight")
    plt.close(figure)
    return path


def sla_over_time(df: pd.DataFrame):
    figure, axes = plt.subplots(figsize=(9, 3.4))
    axes.plot(df["day_index"], df["service_level"] * 100, color=GREY, lw=0.7,
              alpha=0.75, label="Daily SLA")
    axes.plot(df["day_index"], df["sla_rolling_7d"] * 100, color=NAVY, lw=1.8,
              label="7-day rolling mean")
    axes.axhline(CONFIG.sla_target * 100, color=RED, ls="--", lw=1.2,
                 label=f"Target {CONFIG.sla_target:.0%} / {CONFIG.sla_threshold_sec}s")
    axes.set_xlabel("Day index")
    axes.set_ylabel("Service level (%)")
    axes.set_title("Service level over time: 1,251 operating days")
    axes.legend(loc="lower right", frameon=False, ncol=3)
    return _save(figure, "sla_over_time.png")


def sla_categories(df: pd.DataFrame):
    counts = df["sla_category"].value_counts().reindex(
        ["Breach (<70%)", "At risk (70-80%)", "On target (80-90%)", "Excellent (90%+)"]
    )
    colors = [RED, AMBER, TEAL, NAVY]
    figure, axes = plt.subplots(figsize=(6.4, 3.2))
    bars = axes.bar(range(len(counts)), counts.to_numpy(), color=colors, width=0.62)
    axes.set_xticks(range(len(counts)))
    axes.set_xticklabels([label.replace(" (", "\n(") for label in counts.index])
    axes.set_ylabel("Days")
    axes.set_title("Days per service-level band")
    for bar, value in zip(bars, counts.to_numpy()):
        axes.text(bar.get_x() + bar.get_width() / 2, value + 8, f"{value}",
                  ha="center", fontsize=9, color="#333333")
    return _save(figure, "sla_category_distribution.png")


def abandonment_vs_wait(df: pd.DataFrame):
    figure, axes = plt.subplots(figsize=(6.4, 3.6))
    scatter = axes.scatter(df["waiting_time_sec"], df["abandonment_rate"] * 100,
                           c=df["service_level"] * 100, cmap="RdYlGn", s=9,
                           alpha=0.8, vmin=40, vmax=100)
    axes.set_xlabel("Average waiting time (seconds)")
    axes.set_ylabel("Abandonment rate (%)")
    axes.set_title("Abandonment rises with waiting time")
    bar = figure.colorbar(scatter, ax=axes)
    bar.set_label("Service level (%)")
    return _save(figure, "abandonment_vs_wait.png")


def staffing(df: pd.DataFrame):
    figure, axes = plt.subplots(figsize=(9, 3.2))
    window = df.head(180)
    axes.plot(window["day_index"], window["required_agents"], color=NAVY, lw=1.4,
              label="Required agents (Erlang C, 80/20)")
    axes.plot(window["day_index"], window["implied_agents"], color=TEAL, lw=1.4,
              label="Implied agents (from observed SLA)")
    axes.fill_between(window["day_index"], window["required_agents"],
                      window["implied_agents"], color=AMBER, alpha=0.25)
    axes.set_xlabel("Day index (first 180 days)")
    axes.set_ylabel("Agents")
    axes.set_title("Staffing requirement vs implied headcount")
    axes.legend(loc="upper right", frameon=False)
    return _save(figure, "staffing_gap.png")


def forecast_backtest():
    frame = pd.read_csv(REPORTS / "forecast_backtest.csv").sort_values("wape")
    figure, axes = plt.subplots(figsize=(6.4, 3.0))
    colors = [TEAL if model == "holt_winters" else GREY for model in frame["model"]]
    bars = axes.barh(frame["model"], frame["wape"] * 100, color=colors, height=0.6)
    axes.invert_yaxis()
    axes.set_xlabel("WAPE (%) — lower is better")
    axes.set_title("Forecast backtest against naive baselines")
    for bar, value in zip(bars, frame["wape"] * 100):
        axes.text(value + 0.6, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%",
                  va="center", fontsize=8.5)
    return _save(figure, "forecast_backtest.png")


def volume_scenarios():
    frame = pd.read_csv(REPORTS / "volume_scenarios.csv")
    figure, axes = plt.subplots(figsize=(6.4, 3.0))
    axes.plot(frame["volume_multiplier"], frame["mean_service_level"] * 100,
              marker="o", color=NAVY, lw=1.8, label="Mean SLA")
    axes.plot(frame["volume_multiplier"], frame["p10_service_level"] * 100,
              marker="s", color=AMBER, lw=1.4, ls="--", label="10th percentile day")
    axes.axhline(CONFIG.sla_target * 100, color=RED, ls=":", lw=1.2, label="Target")
    axes.set_xlabel("Call volume multiplier (headcount frozen)")
    axes.set_ylabel("Service level (%)")
    axes.set_title("Service level under demand growth")
    axes.legend(frameon=False)
    return _save(figure, "volume_scenarios.png")


def main() -> None:
    df = pd.read_parquet(DATA_PROCESSED / "daily_enriched.parquet")
    paths = [
        sla_over_time(df),
        sla_categories(df),
        abandonment_vs_wait(df),
        staffing(df),
        forecast_backtest(),
        volume_scenarios(),
    ]
    for path in paths:
        print(f"{path.name}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
