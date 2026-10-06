"""
tests/test_feature_constancy.py
================================
Guard against silently dead features: any model feature that is constant within a season
with enough matches means an upstream data source stopped feeding it (issue #0005).

Run: pytest tests/test_feature_constancy.py -v
"""

import pandas as pd
import pytest

from src.models.splits import ENRICHED_PRE_LINEUP_MATCH_FEATURES, PROCESSED_DIR

MIN_MATCHES_PER_SEASON = 30


def constant_features_by_season(mf: pd.DataFrame, features: list) -> dict:
    """Returns {season: [features with <=1 unique value]} for seasons with enough matches."""
    dead = {}
    for season, group in mf.groupby("season"):
        if len(group) < MIN_MATCHES_PER_SEASON:
            continue
        cols = [c for c in features if group[c].nunique(dropna=False) <= 1]
        if cols:
            dead[season] = cols
    return dead


def test_detector_flags_constant_column():
    mf = pd.DataFrame({
        "season": ["2020-2021"] * 40,
        "a": [1.0] * 40,
        "b": list(range(40)),
    })
    assert constant_features_by_season(mf, ["a", "b"]) == {"2020-2021": ["a"]}


# strict xfail: starts failing (XPASS) the moment player data is refreshed, forcing removal of this marker.
@pytest.mark.xfail(strict=True, reason="#0005: 2026/27 has no Understat player data yet (lineup features constant); away_expected_set_piece_score is near-constant in every season")
def test_no_constant_model_features_in_any_season():
    mf = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    dead = constant_features_by_season(mf, ENRICHED_PRE_LINEUP_MATCH_FEATURES)
    assert not dead, f"Constant features per season: { {s: len(c) for s, c in dead.items()} }"
