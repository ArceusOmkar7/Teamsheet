"""
tests/test_fixture_pipeline.py
===============================
Integration and persistence tests for automated fixture prediction pipeline.
"""

import os
import json
import sqlite3
import pytest
import numpy as np
from pathlib import Path

from src.utils.config import DB_PATH
import src.pipeline.fixture_pipeline as fixture_pipeline
from src.pipeline.fixture_pipeline import (
    run_automated_fixture_predictions,
    get_latest_scheduled_predictions,
    init_prediction_table,
    UPCOMING_JSON
)


@pytest.fixture(scope="module")
def prediction_store(tmp_path_factory):
    """Hypothetical test slates never enter the real database or upcoming JSON."""
    root = tmp_path_factory.mktemp("fixture-store")
    patch = pytest.MonkeyPatch()
    original_init = fixture_pipeline.init_prediction_table
    patch.setattr(fixture_pipeline, "DB_PATH", root / "predictions.sqlite")
    patch.setattr(fixture_pipeline, "UPCOMING_JSON", root / "upcoming.json")
    patch.setattr(fixture_pipeline, "SNAPSHOTS_DIR", root / "no-snapshots")
    patch.setattr(fixture_pipeline, "init_prediction_table", lambda: original_init(root / "predictions.sqlite"))
    results = run_automated_fixture_predictions(horizon="pre_lineup", fixtures=[("Arsenal", "Chelsea"), ("Man City", "Liverpool")],
                                               save_db=True, save_json=True)
    yield results, root / "predictions.sqlite"
    patch.undo()


def test_automated_pipeline_execution(prediction_store):
    """Tests execution of automated pipeline with custom small fixture slate."""
    results, _ = prediction_store
    
    assert len(results) == 2
    for r in results:
        probs = r["probabilities"]
        assert np.isclose(probs["home_win_pct"] + probs["draw_pct"] + probs["away_win_pct"], 100.0, atol=0.2)
        assert isinstance(probs["expected_goal_diff"], float)
        if r.get("player_projection_warning"):
            assert r["players"]["home_players"] == []
            assert r["players"]["away_players"] == []
        else:
            assert len(r["players"]["home_players"]) > 0
            assert len(r["players"]["away_players"]) > 0


def test_scheduled_predictions_sqlite_persistence(prediction_store):
    """Verifies that automated prediction runs are persisted to SQLite scheduled_predictions."""
    _, path = prediction_store
    fixture_pipeline.init_prediction_table()
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM scheduled_predictions")
    count = cur.fetchone()[0]
    conn.close()

    assert count > 0, "scheduled_predictions table must contain records"


def test_get_latest_scheduled_predictions(prediction_store):
    """Hypothetical stored slates cannot masquerade as source-verified upcoming games."""
    payload = get_latest_scheduled_predictions()
    assert "predictions" in payload
    assert payload["predictions"] == []
    assert payload["total_fixtures"] == 0


def _snapshot_dirs(root):
    """One complete snapshot and a newer incomplete one (no manifest), as left by an interrupted capture."""
    (root / "20261027T170411Z_complete").mkdir(parents=True)
    (root / "20261027T170411Z_complete" / "manifest.json").write_text("{}")
    (root / "20261027T175524Z_partial").mkdir()
    (root / "20261027T175524Z_partial" / "football_results.csv").write_text("")
    return root / "20261027T170411Z_complete"


def _fpl_fixtures(now):
    import pandas as pd
    kickoff = lambda hours: now + pd.Timedelta(hours=hours)
    return pd.DataFrame({
        "home_team_id": ["ARS", "LIV", "MCI", "CHE", "BOU", "TOT"],
        "away_team_id": ["CHE", "EVE", "BHA", "MUN", "LEE", "CRY"],
        "kickoff_utc": [kickoff(100), kickoff(-60), pd.NaT, kickoff(40), kickoff(-6), kickoff(70)],
        "fpl_finished": [False, True, False, False, False, False],
    })


def test_snapshot_slate_lists_unplayed_future_fixtures_from_latest_complete_snapshot(tmp_path, monkeypatch):
    complete = _snapshot_dirs(tmp_path)
    loaded = []
    now = __import__("pandas").Timestamp("2026-10-27 18:00", tz="UTC")
    monkeypatch.setattr(fixture_pipeline, "load_snapshot", lambda path: loaded.append(path) or ({}, _fpl_fixtures(now), None, {}))
    slate = fixture_pipeline.get_snapshot_fixture_slate(tmp_path, now=now)
    assert loaded == [complete]
    # Finished, already-kicked-off and kickoff-less fixtures are excluded; order is by kickoff.
    assert slate == [("CHE", "MUN"), ("TOT", "CRY"), ("ARS", "CHE")]
    assert fixture_pipeline.get_snapshot_fixture_slate(tmp_path, limit=1, now=now) == [("CHE", "MUN")]


def test_snapshot_slate_is_empty_when_latest_snapshot_fails_validation(tmp_path, monkeypatch):
    _snapshot_dirs(tmp_path)
    def invalid(path):
        raise ValueError("Source hash changed: fpl_fixtures.json")
    monkeypatch.setattr(fixture_pipeline, "load_snapshot", invalid)
    assert fixture_pipeline.get_snapshot_fixture_slate(tmp_path) == []
    assert fixture_pipeline.get_snapshot_fixture_slate(tmp_path / "missing") == []


def test_cached_prediction_served_when_fixture_is_in_snapshot_slate(prediction_store, tmp_path, monkeypatch):
    _snapshot_dirs(tmp_path)
    monkeypatch.setattr(fixture_pipeline, "SNAPSHOTS_DIR", tmp_path)
    now = fixture_pipeline.pd.Timestamp.now(tz="UTC")
    monkeypatch.setattr(fixture_pipeline, "load_snapshot", lambda path: ({}, _fpl_fixtures(now), None, {}))
    payload = get_latest_scheduled_predictions()
    # ARS-CHE is scheduled in the snapshot; the hypothetical MCI-LIV card is not served.
    assert [(p["fixture"]["home_team_code"], p["fixture"]["away_team_code"]) for p in payload["predictions"]] == [("ARS", "CHE")]
    assert payload["total_fixtures"] == 1
    # The served card carries the snapshot's sourced kickoff, not its generation date.
    assert payload["predictions"][0]["fixture"]["kickoff_utc"] == (now + fixture_pipeline.pd.Timedelta(hours=100)).isoformat()


@pytest.mark.parametrize("reason", ["changed", "expired", "legacy"])
def test_cached_players_withhold_stale_eligibility(prediction_store, tmp_path, monkeypatch, reason):
    payload = json.loads(fixture_pipeline.UPCOMING_JSON.read_text(encoding="utf-8"))
    if reason == "changed":
        monkeypatch.setattr(fixture_pipeline, "evidence_token", lambda _: "new-capture")
    for card in payload["predictions"]:
        if reason == "legacy":
            card.pop("player_eligibility", None)
        elif reason == "expired":
            for context in card["player_eligibility"].values():
                context["roster_as_of"] = (fixture_pipeline.pd.Timestamp.now(tz="UTC") - fixture_pipeline.pd.Timedelta(days=8)).isoformat()
    path = tmp_path / "cache.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(fixture_pipeline, "UPCOMING_JSON", path)
    root = tmp_path / "snapshots"
    _snapshot_dirs(root)
    monkeypatch.setattr(fixture_pipeline, "SNAPSHOTS_DIR", root)
    now = fixture_pipeline.pd.Timestamp.now(tz="UTC")
    monkeypatch.setattr(fixture_pipeline, "load_snapshot", lambda _: ({}, _fpl_fixtures(now), None, {}))
    served = get_latest_scheduled_predictions()
    assert served["total_fixtures"] == 1
    card = served["predictions"][0]
    assert card["players"] == {"home_players": [], "away_players": []}
    assert card["player_eligibility"] == {}
    assert "out of date" in card["player_projection_warning"]
    assert card["probabilities"]["home_win_pct"] > 0
