"""Prospective-ledger tests using synthetic fixtures only in temporary test directories."""

import json
import sqlite3

import numpy as np
import pandas as pd
import pytest

from src.data_collection.live_sources import digest
from src.pipeline.live_evaluation import append_forecast, init_ledger, score_forecasts

NOW = pd.Timestamp("2026-10-18T10:00:00Z")
KICKOFF = pd.Timestamp("2026-10-18T14:00:00Z")


@pytest.fixture
def snapshot(tmp_path):
    root = tmp_path / "snapshot"
    root.mkdir()
    (root / "source.json").write_text("{}")
    manifest = {"captured_at_utc": NOW.isoformat(), "sources": {
        "source.json": {"retrieved_at_utc": NOW.isoformat(), "sha256": digest(root / "source.json")}}}
    (root / "manifest.json").write_text(json.dumps(manifest))
    (root / "fit_state.json").write_text("{}")
    return root


def record(path, snapshot, **kwargs):
    args = dict(protocol_id="unit-protocol", match_id="unit-match", recorded_at=NOW, kickoff=KICKOFF,
                latest_training_date="2026-10-17", training_rows=100, snapshot=snapshot,
                state_hash=digest(snapshot / "fit_state.json"), probabilities=[.5, .3, .2])
    args.update(kwargs)
    return append_forecast(path, **args)


def settled_fixtures(kickoff=KICKOFF, confirmed=True):
    fixtures = pd.DataFrame([{"match_id": "unit-match", "kickoff_utc": kickoff}]).set_index("match_id")
    results = pd.DataFrame([{"match_id": "unit-match", "home_goals": 1, "away_goals": 0,
                             "settlement_confirmed": confirmed}])
    return fixtures, results


def test_first_forecast_is_immutable_and_duplicate_run_is_idempotent(tmp_path, snapshot):
    path = tmp_path / "ledger.sqlite"
    assert record(path, snapshot)
    assert not record(path, snapshot, probabilities=[.1, .2, .7])
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT p_home FROM forecasts").fetchone()[0] == .5
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("UPDATE forecasts SET p_home = .1")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM forecasts")


@pytest.mark.parametrize("overrides", [
    {"recorded_at": KICKOFF}, {"recorded_at": KICKOFF + pd.Timedelta(minutes=1)},
    {"latest_training_date": "2026-10-18"}, {"kickoff": KICKOFF + pd.Timedelta(days=2)},
    {"recorded_at": NOW + pd.Timedelta(minutes=16)}, {"probabilities": [.8, .3, -.1]},
    {"market": [None, None, None]}, {"recorded_at": "2026-10-18 10:00"},
    {"recorded_at": NOW - pd.Timedelta(minutes=1)}, {"probabilities": [.5, np.nan, .5]},
])
def test_capture_rejects_invalid_timing_inputs_and_probabilities(tmp_path, snapshot, overrides):
    with pytest.raises((ValueError, TypeError)):
        record(tmp_path / "ledger.sqlite", snapshot, **overrides)


def test_existing_results_without_pre_kickoff_forecasts_are_not_scored(tmp_path):
    fixtures, results = settled_fixtures()
    score = score_forecasts(tmp_path / "ledger.sqlite", "unit-protocol", fixtures, results, NOW + pd.Timedelta(days=1))
    assert score["scored_forecasts"] == 0
    assert score["model_metrics"] is None


def test_only_settled_first_forecast_is_scored(tmp_path, snapshot):
    path = tmp_path / "ledger.sqlite"
    record(path, snapshot)
    fixtures, results = settled_fixtures(confirmed=False)
    score = score_forecasts(path, "unit-protocol", fixtures, results, NOW + pd.Timedelta(days=1))
    assert score["scored_forecasts"] == 0
    assert score["pending_match_ids"] == ["unit-match"]
    results["settlement_confirmed"] = True
    score = score_forecasts(path, "unit-protocol", fixtures, results, NOW + pd.Timedelta(days=1))
    assert score["scored_forecasts"] == 1
    assert score["model_metrics"]["log_loss"] == pytest.approx(round(-np.log(.5), 4))
    assert score["captured_market_metrics"] is None


def test_rescheduled_fixture_is_excluded(tmp_path, snapshot):
    path = tmp_path / "ledger.sqlite"
    record(path, snapshot)
    fixtures, results = settled_fixtures(KICKOFF + pd.Timedelta(days=1))
    score = score_forecasts(path, "unit-protocol", fixtures, results, NOW + pd.Timedelta(days=2))
    assert score["scored_forecasts"] == 0
    assert "kickoff changed" in score["excluded"][0]["reason"]


def test_mutated_forecast_source_blocks_scoring(tmp_path, snapshot):
    path = tmp_path / "ledger.sqlite"
    record(path, snapshot)
    (snapshot / "source.json").write_text('{"changed": true}')
    fixtures, results = settled_fixtures()
    with pytest.raises(ValueError, match="source changed"):
        score_forecasts(path, "unit-protocol", fixtures, results, NOW + pd.Timedelta(days=1))


def test_market_comparison_uses_identical_subset_without_imputation(tmp_path, snapshot):
    path = tmp_path / "ledger.sqlite"
    record(path, snapshot)
    record(path, snapshot, match_id="unit-second", market=[.4, .3, .3])
    fixtures, results = settled_fixtures()
    fixtures.loc["unit-second"] = [KICKOFF]
    results = pd.concat([results, results.assign(match_id="unit-second")], ignore_index=True)
    score = score_forecasts(path, "unit-protocol", fixtures, results, NOW + pd.Timedelta(days=1))
    assert score["model_metrics"]["n"] == 2
    assert score["captured_market_metrics"]["n"] == 1
    assert score["model_on_market_matches"]["n"] == 1
