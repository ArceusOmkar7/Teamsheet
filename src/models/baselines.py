"""
src/models/baselines.py
========================
Naive and Heuristic Baseline Models for Match and Player Prediction.

These baselines set the performance floor that all ML models must beat.
If an ML model cannot beat a naive baseline, something is wrong with the
feature engineering, data splits, or model design.

  Match Baselines (predict H/D/A probabilities):
    MajorityClassMatchBaseline   — always predicts training-set outcome distribution
    TeamFormMatchBaseline        — softmax over last-5 points differential
    EloMatchBaseline             — classic Elo formula with +65 HFA constant
    BookmakerOddsBaseline        — Bet365 pre-closing implied probs (Fri/Tue odds, B365H/D/A)

  Goal Difference Baselines (predict scoreline margin):
    GoalDifferenceBaseline       — Elo gap linear rule: 100 Elo pts ≈ 0.35 goal margin

  Player Baselines (predict performance score):
    PositionAveragePlayerBaseline  — training-set mean by position group (GK/DEF/MID/FWD)
    RollingAveragePlayerBaseline   — player's own rolling 5-match score
    ExposurePer90PlayerBaseline    — exposure-weighted per-90 performance rate
    StartRateAvailabilityBaseline  — recent start frequency as availability proxy
"""

import numpy as np
import pandas as pd
from scipy.special import softmax

class MajorityClassMatchBaseline:
    """Predicts empirical training set outcome distribution (H/D/A) for all matches."""
    def __init__(self):
        self.probs_ = None

    def fit(self, y_train: np.ndarray):
        counts = np.bincount(y_train, minlength=3)
        self.probs_ = counts / float(len(y_train))
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        n_samples = len(X)
        return np.tile(self.probs_, (n_samples, 1))

class TeamFormMatchBaseline:
    """Predicts match outcome probabilities based on 5-game points differential."""
    def fit(self, X_train: pd.DataFrame, y_train: np.ndarray):
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        pts_diff = X["points_diff_last_5"].values
        # Logistic / Softmax scaling
        logits = np.column_stack([
            0.3 + 0.15 * pts_diff,       # Home advantage + diff
            np.zeros_like(pts_diff),     # Draw baseline
            -0.15 * pts_diff             # Away
        ])
        return softmax(logits, axis=1)

class EloMatchBaseline:
    """Predicts match probabilities using dynamic pre-match Elo rating difference."""
    def fit(self, X_train: pd.DataFrame, y_train: np.ndarray):
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        elo_diff = X["elo_diff"].values
        # Classic football Elo expectation with 65-point home advantage
        dr = elo_diff + 65.0
        e_home = 1.0 / (1.0 + 10.0 ** (-dr / 400.0))
        e_away = 1.0 / (1.0 + 10.0 ** (dr / 400.0))
        
        # EPL draw rate baseline ~23% modulated by parity
        draw_prob = np.clip(0.26 - 0.0003 * np.abs(dr), 0.15, 0.30)
        p_home = e_home * (1.0 - draw_prob)
        p_away = e_away * (1.0 - draw_prob)
        
        probs = np.column_stack([p_home, draw_prob, p_away])
        return probs / probs.sum(axis=1, keepdims=True)

class BookmakerOddsBaseline:
    """Extracts Bet365 pre-closing (B365H/D/A) implied probabilities as the benchmark."""
    def predict_proba(self, odds_probs: np.ndarray) -> np.ndarray:
        return odds_probs

class GoalDifferenceBaseline:
    """Predicts expected goal difference based on Elo rating gap."""
    def __init__(self, mode="elo"):
        self.mode = mode
        self.mean_diff_ = 0.20

    def fit(self, X_train: pd.DataFrame, y_train: np.ndarray):
        self.mean_diff_ = float(np.mean(y_train))
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if self.mode == "mean":
            return np.full(len(X), self.mean_diff_)
        elif self.mode == "xg_diff":
            return X["xg_diff_form_last_5"].values
        else:
            # Elo rule of thumb: ~100 Elo points = ~0.35 goal margin
            return 0.20 + (X["elo_diff"].values / 280.0)

# ==============================================================================
# PLAYER BASELINES
# ==============================================================================

class PositionAveragePlayerBaseline:
    """Predicts average performance score by position group."""
    def __init__(self):
        self.pos_means_ = {}
        self.global_mean_ = 2.20

    def fit(self, train_df: pd.DataFrame, y_train: np.ndarray):
        self.global_mean_ = float(np.mean(y_train))
        df = train_df.copy()
        df["target"] = y_train
        self.pos_means_ = df.groupby("position_group")["target"].mean().to_dict()
        return self

    def predict(self, test_df: pd.DataFrame) -> np.ndarray:
        return np.array([self.pos_means_.get(pos, self.global_mean_) for pos in test_df["position_group"]])

class RollingAveragePlayerBaseline:
    """Predicts player's rolling 5-match performance score."""
    def predict(self, test_df: pd.DataFrame) -> np.ndarray:
        return test_df["perf_score_last_5"].values

class ExposurePer90PlayerBaseline:
    """Predicts player's exposure-weighted per-90 performance rate."""
    def predict(self, test_df: pd.DataFrame) -> np.ndarray:
        return test_df["perf_per_90_last_5"].values

class StartRateAvailabilityBaseline:
    """Predicts player match availability using recent start frequency."""
    def predict_proba(self, test_df: pd.DataFrame) -> np.ndarray:
        return np.clip(test_df["start_rate_last_5"].values, 0.05, 0.95)
