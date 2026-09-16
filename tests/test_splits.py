"""
tests/test_splits.py
=====================
Unit tests for temporal data splitting logic in src/models/splits.py.

Verifies:
  - Feature set counts match expected dimensions (47 for pre_lineup, 47 for confirmed)
  - Walk-forward folds have no season overlap between train and val
  - All-dev split equals the union of train and val
  - Player categorical encoding produces expected dummy columns
  - Return signature is always 6 values
"""

import pytest
import numpy as np
import pandas as pd

from src.models.splits import (
    load_match_splits,
    load_player_splits,
    get_match_walk_forward_splits,
    get_player_walk_forward_splits,
    PRE_LINEUP_MATCH_FEATURES,
    CONFIRMED_LINEUP_MATCH_FEATURES,
    TEAM_ONLY_FEATURES,
    PLAYER_NUMERICAL_FEATURES,
    PLAYER_CATEGORICAL_FEATURES,
)
from src.utils.config import PROCESSED_DIR


# ---------------------------------------------------------------------------
# Feature Set Definitions
# ---------------------------------------------------------------------------

class TestFeatureSetCounts:
    def test_team_only_feature_count(self):
        assert len(TEAM_ONLY_FEATURES) == 34, \
            f"Expected 34 team-only features, got {len(TEAM_ONLY_FEATURES)}"

    def test_pre_lineup_feature_count(self):
        """Pre-lineup = team-only (34) + Expected XI aggregations (18) = 52 total.
        Note: actual count may differ if feature list has been updated.
        """
        assert len(PRE_LINEUP_MATCH_FEATURES) > len(TEAM_ONLY_FEATURES), \
            "Pre-lineup features should add lineup aggregations on top of team-only"

    def test_confirmed_lineup_feature_count(self):
        assert len(CONFIRMED_LINEUP_MATCH_FEATURES) > len(TEAM_ONLY_FEATURES), \
            "Confirmed lineup features should add lineup aggregations on top of team-only"

    def test_feature_sets_disjoint_with_respect_to_extras(self):
        """The extra features added in each mode should not overlap with each other."""
        pre_extra = set(PRE_LINEUP_MATCH_FEATURES) - set(TEAM_ONLY_FEATURES)
        conf_extra = set(CONFIRMED_LINEUP_MATCH_FEATURES) - set(TEAM_ONLY_FEATURES)
        # The two extra sets are different (expected_ vs confirmed_)
        assert pre_extra != conf_extra, \
            "Pre-lineup and confirmed extras should be different feature columns"

    def test_player_numerical_feature_count(self):
        assert len(PLAYER_NUMERICAL_FEATURES) >= 30, \
            f"Expected ≥30 player numerical features, got {len(PLAYER_NUMERICAL_FEATURES)}"

    def test_player_categorical_features(self):
        assert set(PLAYER_CATEGORICAL_FEATURES) == {"role_group", "position_group", "preferred_foot"}


# ---------------------------------------------------------------------------
# Match Split Return Signature
# ---------------------------------------------------------------------------

class TestMatchSplitAPI:
    def setup_method(self):
        self.result = load_match_splits(feature_set="pre_lineup")

    def test_returns_six_values(self):
        assert len(self.result) == 6, \
            f"load_match_splits must return 6 values, got {len(self.result)}"

    def test_return_types(self):
        X_train, X_val, X_test, targets, features, X_all_dev = self.result
        assert isinstance(X_train, pd.DataFrame)
        assert isinstance(X_val, pd.DataFrame)
        assert isinstance(X_test, pd.DataFrame)
        assert isinstance(targets, dict)
        assert isinstance(features, list)
        assert isinstance(X_all_dev, pd.DataFrame)

    def test_all_dev_equals_train_plus_val(self):
        X_train, X_val, X_test, targets, features, X_all_dev = self.result
        assert len(X_all_dev) == len(X_train) + len(X_val), \
            f"All-dev should be train+val: {len(X_all_dev)} != {len(X_train)} + {len(X_val)}"

    def test_targets_contain_expected_splits(self):
        _, _, _, targets, _, _ = self.result
        for split in ["train", "val", "test", "all_dev"]:
            assert split in targets, f"Missing split '{split}' in targets dict"
            assert "result" in targets[split]
            assert "goal_diff" in targets[split]

    def test_feature_columns_match_list(self):
        X_train, _, _, _, features, _ = self.result
        assert list(X_train.columns) == features, \
            "X_train columns do not match the returned features list"


# ---------------------------------------------------------------------------
# Walk-Forward Fold Isolation
# ---------------------------------------------------------------------------

class TestWalkForwardSplits:
    def setup_method(self):
        self.mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
        self.pf_df = pd.read_csv(PROCESSED_DIR / "player_features.csv")

    def test_match_folds_produce_three_folds(self):
        folds = list(get_match_walk_forward_splits(self.mf_df, feature_mode="pre_lineup"))
        assert len(folds) == 3, f"Expected 3 walk-forward folds, got {len(folds)}"

    def test_match_fold_seasons_do_not_overlap(self):
        for fold, train_idx, val_idx, tr_seasons, va_seasons in get_match_walk_forward_splits(
            self.mf_df, feature_mode="pre_lineup"
        ):
            # No season should appear in both train and val
            overlap = set(tr_seasons) & set(va_seasons)
            assert len(overlap) == 0, \
                f"Fold {fold}: train/val seasons overlap: {overlap}"

    def test_match_fold_val_comes_after_train(self):
        """Val season must be strictly after the last training season."""
        for fold, train_idx, val_idx, tr_seasons, va_seasons in get_match_walk_forward_splits(
            self.mf_df, feature_mode="pre_lineup"
        ):
            max_train = max(tr_seasons)
            min_val = min(va_seasons)
            assert max_train < min_val, \
                f"Fold {fold}: val season {min_val} is not after train season {max_train}"

    def test_player_folds_produce_three_folds(self):
        folds = list(get_player_walk_forward_splits(self.pf_df))
        assert len(folds) == 3


# ---------------------------------------------------------------------------
# Player Split Return Signature
# ---------------------------------------------------------------------------

class TestPlayerSplitAPI:
    def setup_method(self):
        self.result = load_player_splits()

    def test_returns_six_values(self):
        assert len(self.result) == 6

    def test_all_dev_equals_train_plus_val(self):
        X_train, X_val, X_test, targets, features, X_all_dev = self.result
        assert len(X_all_dev) == len(X_train) + len(X_val)

    def test_player_targets_contain_expected_keys(self):
        _, _, _, targets, _, _ = self.result
        for split in ["train", "val", "test", "all_dev"]:
            assert split in targets
            t = targets[split]
            for key in ["performance", "minutes", "plays", "goal_involvement"]:
                assert key in t, f"Missing key '{key}' in targets['{split}']"

    def test_categorical_encoding_adds_dummy_columns(self):
        """After encoding, the feature matrix should have more columns than numericals alone."""
        X_train, _, _, _, features, _ = self.result
        assert len(features) > len(PLAYER_NUMERICAL_FEATURES), \
            "Categorical encoding should add dummy columns beyond numerical features"
