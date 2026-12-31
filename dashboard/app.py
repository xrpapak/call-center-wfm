"""Streamlit dashboard for the call center WFM analysis."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

st.set_page_config(page_title="Call Center WFM", page_icon="📞", layout="wide")


@st.cache_data
def load_daily() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / "daily_enriched.parquet")


@st.cache_data
def load_mart(name: str) -> pd.DataFrame:
    connection = duckdb.connect(str(PROCESSED / "wfm.duckdb"), read_only=True)
    try:
        return connection.execute(f"SELECT * FROM {name}").df()
    finally:
        connection.close()


@st.cache_data
def load_report(name: str) -> pd.DataFrame:
    return pd.read_csv(REPORTS / name)


def main() -> None:
    daily = load_daily()
    summary = json.loads((REPORTS / "kpi_summary.json").read_text(encoding="utf-8"))

    st.title("Call Center Workforce Management")
    st.caption(
        f"{summary['days']:,} days · {summary['total_calls']:,} calls · "
        f"80/20 SLA target"
    )

    with st.sidebar:
        st.header("Filters")
        bands = st.multiselect("SLA band", sorted(daily["sla_category"].unique()),
                               default=sorted(daily["sla_category"].unique()))
        low, high = st.slider("Day range", int(daily["day_index"].min()),
                              int(daily["day_index"].max()),
                              (int(daily["day_index"].min()), int(daily["day_index"].max())))
    view = daily[daily["sla_category"].isin(bands) & daily["day_index"].between(low, high)]
    if view.empty:
        st.warning("No data for these filters.")
        return

    columns = st.columns(5)
    columns[0].metric("Mean SLA", f"{view['service_level'].mean():.1%}",
                      f"{(view['service_level'].mean() - 0.80) * 100:+.1f} pp vs target")
    columns[1].metric("Abandonment", f"{view['abandonment_rate'].mean():.1%}")
    columns[2].metric("Average wait", f"{view['answer_speed_sec'].mean():.0f} sec")
    columns[3].metric("Required agents", f"{view['required_agents'].mean():.1f}")
    columns[4].metric("Occupancy", f"{view['occupancy'].mean():.1%}")

    overview, staffing, money, forecast_tab, catalogue = st.tabs(
        ["Overview", "Staffing", "Cost", "Forecast", "Questions"]
    )

    with overview:
        long = view[["day_index", "service_level", "sla_rolling_7d"]].melt(
            id_vars="day_index", var_name="Series", value_name="SLA"
        )
        figure = px.line(long, x="day_index", y="SLA", color="Series",
                         title="Daily SLA and 7-day rolling mean")
        figure.add_hline(y=0.80, line_dash="dash", line_color="red")
        st.plotly_chart(figure, width="stretch")
        left, right = st.columns(2)
        left.plotly_chart(px.histogram(view, x="abandonment_rate", nbins=40,
                                       title="Abandonment distribution"), width="stretch")
        right.plotly_chart(px.scatter(view, x="waiting_time_sec", y="abandonment_rate",
                                      color="sla_category", title="Waiting time vs abandonment"),
                           width="stretch")

    with staffing:
        st.plotly_chart(px.bar(load_mart("mart_volume_quartile"), x="volume_quartile",
                               y="avg_sla_pct", title="Service level by volume quartile"),
                        width="stretch")
        st.dataframe(load_mart("mart_staffing").head(200), width="stretch")

    with money:
        st.dataframe(load_report("cost_savings.csv"), width="stretch")
        st.dataframe(load_report("volume_scenarios.csv"), width="stretch")

    with forecast_tab:
        st.dataframe(load_report("forecast_backtest.csv"), width="stretch")
        band = load_report("forecast_next_14d.csv").melt(
            id_vars="day_index", var_name="Series", value_name="Calls"
        )
        st.plotly_chart(px.line(band, x="day_index", y="Calls", color="Series",
                                title="14-day call volume forecast"),
                        width="stretch")

    with catalogue:
        manifest = load_report("questions/_manifest.csv")
        st.dataframe(manifest, width="stretch")
        chosen = st.selectbox("Open answer", manifest["id"] + " — " + manifest["title"])
        question_id = chosen.split(" — ")[0]
        st.dataframe(load_report(f"questions/{question_id}.csv"), width="stretch")


main()
