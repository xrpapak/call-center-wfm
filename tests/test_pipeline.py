"""Tests for ingestion, feature engineering and the question catalogue."""

import duckdb
import pandas as pd
import pytest

from wfm import metrics, questions
from wfm.config import CONFIG, DATA_RAW, SQL_DIR


@pytest.fixture(scope="module")
def raw():
    return metrics.load_raw(DATA_RAW / "call_center_data.csv")


@pytest.fixture(scope="module")
def enriched(raw):
    return metrics.enrich(raw, CONFIG)


def test_raw_has_expected_shape(raw):
    assert len(raw) == 1251
    assert raw["day_index"].is_unique


def test_durations_are_parsed_to_seconds(raw):
    assert raw["talk_duration_sec"].between(1, 3600).all()
    assert raw["answer_speed_sec"].min() >= 0


def test_percentages_are_fractions(raw):
    assert raw["service_level"].between(0, 1).all()
    assert raw["answer_rate"].between(0, 1).all()


def test_answered_plus_abandoned_equals_incoming(raw):
    assert (raw["answered_calls"] + raw["abandoned_calls"] == raw["incoming_calls"]).all()


def test_enrichment_has_no_missing_kpis(enriched):
    columns = ["offered_load_erlangs", "required_agents", "implied_agents",
               "staffing_gap", "occupancy", "sla_category"]
    assert enriched[columns].notna().all().all()


def test_required_agents_are_positive_integers(enriched):
    assert (enriched["required_agents"] >= 1).all()
    assert enriched["required_agents"].dtype.kind in "iu"


def test_sla_categories_cover_every_day(enriched):
    assert enriched["sla_category"].nunique() == 4
    assert (enriched["sla_category"] != "nan").all()


def test_catalogue_parses_without_duplicates():
    catalogue = questions.parse_catalogue()
    assert len(catalogue) >= 60
    ids = [q["id"] for q in catalogue]
    assert len(ids) == len(set(ids))
    assert all(q["sql"].strip() for q in catalogue)


def test_every_catalogued_question_executes(enriched, tmp_path):
    connection = duckdb.connect()
    connection.register("daily_enriched", enriched)
    for path in sorted(SQL_DIR.glob("[0-9]*.sql")):
        connection.execute(path.read_text(encoding="utf-8"))
    manifest = questions.run_catalogue(connection, tmp_path)
    failed = manifest[manifest["status"] != "ok"]
    assert failed.empty, failed[["id", "error"]].to_string()
    connection.close()
