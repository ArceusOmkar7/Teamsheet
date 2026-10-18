"""Exercise real-data player chronology, inference parity and saved model evidence."""
import json
import hashlib

import joblib
import numpy as np
import pandas as pd
import pytest

from src.models.player_projection import (
    ARTIFACT, FEATURES, TARGETS, PlayerProjector, load_observations,
    training_rows, feature_row, _predict, _metric,
)
from src.utils.config import MODELS_DIR


@pytest.fixture(scope="module")
def observations():
    return load_observations()


def test_training_uses_strictly_earlier_appearances(observations):
    rows = training_rows(observations)
    assert (rows.history_date < rows.date).all()
    assert np.isfinite(rows[FEATURES].to_numpy()).all()
    assert not any("target" in c or "card" in c or "label" in c for c in FEATURES)
    assert not any(c in FEATURES for c in ["age", "height_cm", "is_starter"])


def test_training_and_inference_history_are_identical(observations):
    rows = training_rows(observations)
    row = rows.iloc[len(rows) // 2]
    past = observations[observations.player_id.eq(row.player_id) & observations.date.lt(row.date)]
    assert feature_row(past) == pytest.approx(row[FEATURES].astype(float).to_dict())
    changed = observations.copy()
    changed.loc[changed.player_match_id.eq(row.player_match_id), "goals"] += 100
    same = training_rows(changed).set_index("player_match_id").loc[row.player_match_id]
    assert same[FEATURES].astype(float).to_dict() == pytest.approx(row[FEATURES].astype(float).to_dict())


def test_saved_weights_reproduce_reported_retrospective_scores(observations):
    bundle = joblib.load(MODELS_DIR / ARTIFACT)
    report = json.loads((MODELS_DIR / "player_projection_report.json").read_text())
    assert hashlib.sha256((MODELS_DIR / ARTIFACT).read_bytes()).hexdigest() == report["artifact_sha256"]
    rows = training_rows(observations)
    test = rows[rows.season.eq("2025-2026")]
    assert bundle["report"]["fit_through"] < "2024-08-01"
    for task in TARGETS:
        score = _metric(test[task], _predict(bundle["models"][task], test, task), task)
        assert score == pytest.approx(report["metrics"][task]["retrospective"]["selected"], abs=1e-12)


def test_inference_excludes_same_day_and_future_rows(observations):
    projector = PlayerProjector()
    player = observations.groupby("player_id").size().idxmax()
    result = projector.predict({player}, "2025-01-01")
    assert len(result) == 1
    assert result.iloc[0].history_as_of < "2025-01-01"
    past_only = projector.observations[projector.observations.date.lt("2025-01-01")].copy()
    projector.observations = past_only
    pd.testing.assert_frame_equal(result, projector.predict({player}, "2025-01-01"))
    assert projector.predict({"NO_SOURCED_PLAYER"}, "2025-01-01").empty
