"""
tests/test_baselines.py
========================
Unit tests for all baseline model classes in src/models/baselines.py.

Verifies:
  - Probability outputs are valid (sum to 1, in [0,1])
  - Direction of predictions matches intuition (stronger team → higher win prob)
  - Goal difference baselines respond correctly to Elo gap
  - Player baselines return correct shapes
"""

import pytest
import numpy as np
import pandas as pd

from src.models.baselines import (
    MajorityClassMatchBaseline,
    TeamFormMatchBaseline,
    EloMatchBaseline,
    GoalDifferenceBaseline,
    PositionAveragePlayerBaseline,
    RollingAveragePlayerBaseline,
    ExposurePer90PlayerBaseline,
    StartRateAvailabilityBaseline,
)


# ---------------------------------------------------------------------------
# Match Baselines
# ---------------------------------------------------------------------------

class TestMajorityClassBaseline:
    def setup_method(self):
        # Training set: 60% Home, 20% Draw, 20% Away
        self.y_train = np.array([0] * 60 + [1] * 20 + [2] * 20)
        self.X_test = pd.DataFrame({"elo_diff": [0.0] * 10})
        self.baseline = MajorityClassMatchBaseline().fit(self.y_train)

    def test_probs_sum_to_one(self):
        probs = self.baseline.predict_proba(self.X_test)
        assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-6).all()

    def test_probs_in_unit_range(self):
        probs = self.baseline.predict_proba(self.X_test)
        assert (probs >= 0.0).all() and (probs <= 1.0).all()

    def test_output_shape(self):
        probs = self.baseline.predict_proba(self.X_test)
        assert probs.shape == (10, 3)

    def test_home_win_dominant(self):
        """Majority class (Home=60%) should be the highest probability."""
        probs = self.baseline.predict_proba(self.X_test)
        assert (probs[:, 0] > probs[:, 1]).all()  # home > draw
        assert (probs[:, 0] > probs[:, 2]).all()  # home > away


class TestEloBaselineDirectionality:
    """Elo gap should translate to directionally correct win probabilities."""

    def setup_method(self):
        self.baseline = EloMatchBaseline().fit(
            pd.DataFrame({"elo_diff": [0.0]}), np.array([0])
        )

    def test_positive_elo_gap_favours_home(self):
        # Home team 200 Elo points stronger → home win probability > away
        X = pd.DataFrame({"elo_diff": [200.0]})
        probs = self.baseline.predict_proba(X)
        assert probs[0, 0] > probs[0, 2], "Home should win more often with +200 Elo"

    def test_negative_elo_gap_favours_away(self):
        # Home team 200 Elo points weaker → away win probability > home
        X = pd.DataFrame({"elo_diff": [-200.0]})
        probs = self.baseline.predict_proba(X)
        assert probs[0, 2] > probs[0, 0], "Away should win more often with -200 Elo"

    def test_equal_elo_balanced(self):
        # Equal teams: home advantage shifts home slightly above away
        X = pd.DataFrame({"elo_diff": [0.0]})
        probs = self.baseline.predict_proba(X)
        assert probs[0, 0] > probs[0, 2], "Home advantage should give slight edge at parity"

    def test_probabilities_valid_simplex(self):
        X = pd.DataFrame({"elo_diff": [-300.0, 0.0, 300.0]})
        probs = self.baseline.predict_proba(X)
        assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-4).all()
        assert (probs >= 0).all() and (probs <= 1).all()


class TestTeamFormBaseline:
    def setup_method(self):
        self.baseline = TeamFormMatchBaseline().fit(
            pd.DataFrame({"points_diff_last_5": [0.0]}), np.array([0])
        )

    def test_positive_form_diff_favours_home(self):
        # Home team has won last 5, away has lost last 5
        X = pd.DataFrame({"points_diff_last_5": [15.0]})
        probs = self.baseline.predict_proba(X)
        assert probs[0, 0] > probs[0, 2]

    def test_output_is_valid_simplex(self):
        X = pd.DataFrame({"points_diff_last_5": [-5.0, 0.0, 5.0]})
        probs = self.baseline.predict_proba(X)
        assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-4).all()
        assert probs.shape == (3, 3)


class TestGoalDifferenceBaseline:
    def setup_method(self):
        X_train = pd.DataFrame({
            "elo_diff": [0.0],
            "xg_diff_form_last_5": [0.0],
        })
        self.baseline_elo = GoalDifferenceBaseline(mode="elo").fit(X_train, np.array([0.2]))
        self.baseline_mean = GoalDifferenceBaseline(mode="mean").fit(X_train, np.array([1.0, 2.0, 0.5]))

    def test_elo_mode_positive_gap_predicts_positive_margin(self):
        X = pd.DataFrame({"elo_diff": [200.0], "xg_diff_form_last_5": [0.0]})
        preds = self.baseline_elo.predict(X)
        assert preds[0] > 0.2, "200 Elo gap should predict home team wins by more than avg"

    def test_mean_mode_returns_training_average(self):
        X = pd.DataFrame({"elo_diff": [0.0], "xg_diff_form_last_5": [0.0]})
        preds = self.baseline_mean.predict(X)
        assert np.isclose(preds[0], 1.1667, atol=0.01)  # mean of [1.0, 2.0, 0.5]

    def test_all_modes_produce_scalar_output(self):
        X = pd.DataFrame({"elo_diff": [100.0], "xg_diff_form_last_5": [0.5]})
        for mode in ["elo", "mean", "xg_diff"]:
            b = GoalDifferenceBaseline(mode=mode)
            b.fit(X, np.array([0.5]))
            preds = b.predict(X)
            assert preds.shape == (1,)


# ---------------------------------------------------------------------------
# Player Baselines
# ---------------------------------------------------------------------------

class TestPlayerBaselines:
    def setup_method(self):
        np.random.seed(42)
        n = 100
        self.train_df = pd.DataFrame({
            "position_group": np.random.choice(["GK", "DEF", "MID", "FWD"], n),
            "perf_score_last_5": np.random.uniform(1.0, 8.0, n),
            "perf_per_90_last_5": np.random.uniform(0.5, 4.0, n),
            "avg_minutes_last_5": np.random.uniform(45, 90, n),
            "start_rate_last_5": np.random.uniform(0.0, 1.0, n),
        })
        self.y_train = np.random.uniform(1.0, 10.0, n)
        self.test_df = self.train_df.copy()

    def test_position_average_shape_matches_input(self):
        baseline = PositionAveragePlayerBaseline().fit(self.train_df, self.y_train)
        preds = baseline.predict(self.test_df)
        assert preds.shape == (len(self.test_df),)

    def test_position_average_values_are_positive(self):
        baseline = PositionAveragePlayerBaseline().fit(self.train_df, self.y_train)
        preds = baseline.predict(self.test_df)
        assert (preds > 0).all()

    def test_rolling_average_returns_perf_score_column(self):
        baseline = RollingAveragePlayerBaseline()
        preds = baseline.predict(self.test_df)
        assert np.allclose(preds, self.test_df["perf_score_last_5"].values)

    def test_exposure_per90_returns_correct_column(self):
        baseline = ExposurePer90PlayerBaseline()
        preds = baseline.predict(self.test_df)
        assert np.allclose(preds, self.test_df["perf_per_90_last_5"].values)

    def test_start_rate_availability_clipped_to_unit_interval(self):
        # Inject out-of-range values
        df = self.test_df.copy()
        df.loc[0, "start_rate_last_5"] = -0.5   # too low
        df.loc[1, "start_rate_last_5"] = 1.5    # too high
        baseline = StartRateAvailabilityBaseline()
        preds = baseline.predict_proba(df)
        assert (preds >= 0.05).all() and (preds <= 0.95).all()
