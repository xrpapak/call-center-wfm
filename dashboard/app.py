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
        f"{summary['days']:,} ημέρες · {summary['total_calls']:,} κλήσεις · "
        f"στόχος SLA 80/20"
    )

    with st.sidebar:
        st.header("Φίλτρα")
        bands = st.multiselect("Ζώνη SLA", sorted(daily["sla_category"].unique()),
                               default=sorted(daily["sla_category"].unique()))
        low, high = st.slider("Εύρος ημερών", int(daily["day_index"].min()),
                              int(daily["day_index"].max()),
                              (int(daily["day_index"].min()), int(daily["day_index"].max())))
    view = daily[daily["sla_category"].isin(bands) & daily["day_index"].between(low, high)]
    if view.empty:
        st.warning("Κανένα δεδομένο για αυτά τα φίλτρα.")
        return

    columns = st.columns(5)
    columns[0].metric("Μέσο SLA", f"{view['service_level'].mean():.1%}",
                      f"{(view['service_level'].mean() - 0.80) * 100:+.1f} μ.β. vs στόχο")
    columns[1].metric("Εγκατάλειψη", f"{view['abandonment_rate'].mean():.1%}")
    columns[2].metric("Μέση αναμονή", f"{view['answer_speed_sec'].mean():.0f} δευτ.")
    columns[3].metric("Απαιτούμενο προσωπικό", f"{view['required_agents'].mean():.1f}")
    columns[4].metric("Πληρότητα", f"{view['occupancy'].mean():.1%}")

    overview, staffing, money, forecast_tab, catalogue = st.tabs(
        ["Επισκόπηση", "Στελέχωση", "Κόστος", "Πρόβλεψη", "Ερωτήματα"]
    )

    with overview:
        long = view[["day_index", "service_level", "sla_rolling_7d"]].melt(
            id_vars="day_index", var_name="Σειρά", value_name="SLA"
        )
        figure = px.line(long, x="day_index", y="SLA", color="Σειρά",
                         title="SLA ανά ημέρα και κυλιόμενος μέσος 7 ημερών")
        figure.add_hline(y=0.80, line_dash="dash", line_color="red")
        st.plotly_chart(figure, width="stretch")
        left, right = st.columns(2)
        left.plotly_chart(px.histogram(view, x="abandonment_rate", nbins=40,
                                       title="Κατανομή εγκατάλειψης"), width="stretch")
        right.plotly_chart(px.scatter(view, x="waiting_time_sec", y="abandonment_rate",
                                      color="sla_category", title="Αναμονή vs εγκατάλειψη"),
                           width="stretch")

    with staffing:
        st.plotly_chart(px.bar(load_mart("mart_volume_quartile"), x="volume_quartile",
                               y="avg_sla_pct", title="SLA ανά τεταρτημόριο όγκου"),
                        width="stretch")
        st.dataframe(load_mart("mart_staffing").head(200), width="stretch")

    with money:
        st.dataframe(load_report("cost_savings.csv"), width="stretch")
        st.dataframe(load_report("volume_scenarios.csv"), width="stretch")

    with forecast_tab:
        st.dataframe(load_report("forecast_backtest.csv"), width="stretch")
        band = load_report("forecast_next_14d.csv").melt(
            id_vars="day_index", var_name="Σειρά", value_name="Κλήσεις"
        )
        st.plotly_chart(px.line(band, x="day_index", y="Κλήσεις", color="Σειρά",
                                title="Πρόβλεψη όγκου κλήσεων 14 ημερών"),
                        width="stretch")

    with catalogue:
        manifest = load_report("questions/_manifest.csv")
        st.dataframe(manifest, width="stretch")
        chosen = st.selectbox("Άνοιγμα απάντησης", manifest["id"] + " — " + manifest["title"])
        question_id = chosen.split(" — ")[0]
        st.dataframe(load_report(f"questions/{question_id}.csv"), width="stretch")


main()
