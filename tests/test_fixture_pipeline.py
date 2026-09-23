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
from src.pipeline.fixture_pipeline import (
    run_automated_fixture_predictions,
    get_latest_scheduled_predictions,
    init_prediction_table,
    UPCOMING_JSON
)


def test_automated_pipeline_execution():
    """Tests execution of automated pipeline with custom small fixture slate."""
    slate = [
        ("Arsenal", "Chelsea"),
        ("Man City", "Liverpool")
    ]
    
    results = run_automated_fixture_predictions(horizon="pre_lineup", fixtures=slate, save_db=True, save_json=True)
    
    assert len(results) == 2
    for r in results:
        probs = r["probabilities"]
        assert np.isclose(probs["home_win_pct"] + probs["draw_pct"] + probs["away_win_pct"], 100.0, atol=0.2)
        assert isinstance(probs["expected_goal_diff"], float)
        assert len(r["players"]["home_players"]) > 0
        assert len(r["players"]["away_players"]) > 0


def test_scheduled_predictions_sqlite_persistence():
    """Verifies that automated prediction runs are persisted to SQLite scheduled_predictions."""
    init_prediction_table()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM scheduled_predictions")
    count = cur.fetchone()[0]
    conn.close()

    assert count > 0, "scheduled_predictions table must contain records"


def test_get_latest_scheduled_predictions():
    """Verifies retrieving latest scheduled predictions returns valid structure."""
    payload = get_latest_scheduled_predictions()
    assert "predictions" in payload
    assert len(payload["predictions"]) > 0
    first_pred = payload["predictions"][0]
    assert "fixture" in first_pred
    assert "probabilities" in first_pred
    assert "market_comparison" in first_pred
