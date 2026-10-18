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
