"""End-to-end pipeline: raw CSV -> enriched parquet -> SQL marts -> reports."""

from __future__ import annotations

import json

import duckdb
import pandas as pd

from wfm import anomaly, cost, erlang, forecast, metrics, questions, simulate, stats
from wfm.config import CONFIG, DATA_PROCESSED, DATA_RAW, REPORTS, SQL_DIR


def _write(frame: pd.DataFrame, name: str) -> None:
    frame.to_csv(REPORTS / name, index=False)


def build_marts(connection: duckdb.DuckDBPyConnection) -> None:
    """Run the layered SQL: staging view, intermediate model, presentation marts."""
    for path in sorted(SQL_DIR.glob("[0-9]*.sql")):
        connection.execute(path.read_text(encoding="utf-8"))


def kpi_summary(df: pd.DataFrame) -> dict[str, float]:
    sla_low, sla_high = stats.bootstrap_ci(df["service_level"])
    abandon_low, abandon_high = stats.bootstrap_ci(df["abandonment_rate"])
    test = stats.one_sample_proportion_test(int(df["sla_met"].sum()), len(df), CONFIG.sla_target)
    return {
        "days": int(len(df)),
        "total_calls": int(df["incoming_calls"].sum()),
        "total_abandoned": int(df["abandoned_calls"].sum()),
        "mean_service_level": float(df["service_level"].mean()),
        "service_level_ci_low": sla_low,
        "service_level_ci_high": sla_high,
        "mean_abandonment_rate": float(df["abandonment_rate"].mean()),
        "abandonment_ci_low": abandon_low,
        "abandonment_ci_high": abandon_high,
        "share_days_meeting_sla": float(df["sla_met"].mean()),
        "sla_target_test_p_value": test["p_value"],
        "mean_answer_speed_sec": float(df["answer_speed_sec"].mean()),
        "mean_handle_time_sec": float(df["handle_time_sec"].mean()),
        "mean_offered_load_erlangs": float(df["offered_load_erlangs"].mean()),
        "mean_required_agents": float(df["required_agents"].mean()),
        "mean_implied_agents": float(df["implied_agents"].mean()),
        "mean_staffing_gap": float(df["staffing_gap"].mean()),
        "mean_occupancy": float(df["occupancy"].mean()),
    }


def main() -> None:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    raw = metrics.load_raw(DATA_RAW / "call_center_data.csv")
    df = metrics.enrich(raw, CONFIG)
    df.to_parquet(DATA_PROCESSED / "daily_enriched.parquet", index=False)

    connection = duckdb.connect(str(DATA_PROCESSED / "wfm.duckdb"))
    connection.execute(
        f"CREATE OR REPLACE VIEW daily_enriched AS SELECT * FROM "
        f"read_parquet('{DATA_PROCESSED / 'daily_enriched.parquet'}')"
    )
    build_marts(connection)

    summary = kpi_summary(df)
    (REPORTS / "kpi_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    _write(forecast.backtest(df.set_index("day_index")["incoming_calls"]), "forecast_backtest.csv")
    _write(forecast.forecast_next(df.set_index("day_index")["incoming_calls"]), "forecast_next_14d.csv")
    _write(anomaly.flag_univariate(df), "anomalies_service_level.csv")
    _write(anomaly.isolation_forest_flags(df), "anomalies_multivariate.csv")
    _write(anomaly.cusum_change_points(df["service_level"]), "change_points.csv")
    _write(simulate.volume_scenarios(df), "volume_scenarios.csv")
    _write(pd.DataFrame([simulate.monte_carlo_service_level(df, int(round(df["implied_agents"].mean())))]),
           "monte_carlo_sla.csv")
    _write(pd.DataFrame([cost.annualised_savings(df)]), "cost_savings.csv")
    _write(pd.DataFrame([stats.correlation_with_ci(df["waiting_time_sec"], df["service_level"])]),
           "correlation_wait_vs_sla.csv")

    predicted = erlang.service_level_array(
        int(round(df["implied_agents"].mean())),
        df["offered_load_erlangs"].to_numpy(),
        df["handle_time_sec"].to_numpy(),
        CONFIG.sla_threshold_sec,
    )
    _write(pd.DataFrame([{
        "observed_mean_sla": float(df["service_level"].mean()),
        "erlang_c_predicted_mean_sla": float(predicted.mean()),
        "calibration_gap_pp": float((predicted.mean() - df["service_level"].mean()) * 100),
        "agents_used": int(round(df["implied_agents"].mean())),
    }]), "model_calibration.csv")

    manifest = questions.run_catalogue(connection)
    connection.close()

    failed = manifest[manifest["status"] != "ok"]
    print(f"questions: {len(manifest)} total, {len(failed)} failed")
    if len(failed):
        print(failed[["id", "error"]].to_string(index=False))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
