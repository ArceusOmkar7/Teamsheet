"""
src/models/score_model.py
=========================
Production match model: Poisson score matrix on the odds-derived Elo (b2-08, chosen in b2-09).

Inputs:  data/phase_b/history.csv (verified 2005/06-2025/26 results and Bet365 pre-closing odds,
         python -m src.data_collection.historical_backfill) plus the current season's played matches
         from data/raw/football_data/combined_football_data.csv (daily ingestion).
Outputs: models/score_model.json (GLM coefficients, diagonal inflation, training seasons, input
         hash) and per-fixture goal rates, 1X2, expected goal difference and P(over 2.5).

Design decisions:
  - Identical to the pre-registered forecaster odds_elo_poisson_diag: odds Elo k 120, home 0 from
    proportional de-vigged pre-closing odds (src/models/ratings.py); home and away goals as Poisson
    GLMs on the standardised odds_elo_diff; draws scaled by 1 + inflation, fitted by 1X2 likelihood
    and bounded to [-0.5, 1]. Development 2021/22-2024/25: -0.0234 [-0.0358, -0.0119] log loss
    against the odds-Elo GBDT ensemble (experiments/b2/results/b2-09-production-model_development.md).
  - Fitted once on 2007/08 up to the last completed season and persisted; never refit mid-season.
  - Ratings use every played match's own pre-closing odds only after it is played; an upcoming
    fixture's odds are never an input. A match without valid odds does not move the ratings.

Run: python -m src.models.score_model --fit
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import poisson
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data_collection.historical_backfill import OUT_DIR, team_id
from src.models.benchmark import LABELS, log_loss_per_match
from src.models.devig import devig
from src.models.ratings import odds_elo
from src.utils.config import MODELS_DIR, RAW_FOOTBALL_DATA_DIR

HISTORY_PATH = OUT_DIR / "history.csv"
CURRENT_PATH = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
MODEL_PATH = MODELS_DIR / "score_model.json"
ODDS_ELO_K, ODDS_ELO_HOME = 120, 0
FIRST_TRAIN_SEASON = "2007-2008"
PRE_CLOSING = ["B365H", "B365D", "B365A"]
PROB_COLS = ["p_home", "p_draw", "p_away"]
MAX_GOALS = 10


def score_matrix_1x2(home_rate, away_rate, inflation: float, max_goals: int = MAX_GOALS) -> np.ndarray:
    """1X2 from independent Poisson scores with the diagonal (draws) scaled by 1 + inflation."""
    goals = np.arange(max_goals + 1)
    grid = poisson.pmf(goals[None, :, None], home_rate[:, None, None]) * poisson.pmf(goals[None, None, :], away_rate[:, None, None])
    diagonal = np.trace(grid, axis1=1, axis2=2)
    home, away = np.tril(grid, -1).sum(axis=(1, 2)), np.triu(grid, 1).sum(axis=(1, 2))
    probs = np.column_stack([home, (1 + inflation) * diagonal, away])
    return probs / probs.sum(axis=1, keepdims=True)


def score_grid(home_rate, away_rate, inflation: float, max_goals: int = MAX_GOALS) -> np.ndarray:
    """Normalised score probabilities [match, home goals, away goals] with the inflated diagonal."""
    goals = np.arange(max_goals + 1)
    grid = poisson.pmf(goals[None, :, None], home_rate[:, None, None]) * poisson.pmf(goals[None, None, :], away_rate[:, None, None])
    grid[:, goals, goals] *= 1 + inflation
    return grid / grid.sum(axis=(1, 2), keepdims=True)


def current_season_matches(path: Path = CURRENT_PATH, after_season: str = "2025-2026") -> pd.DataFrame:
    """Played matches of seasons after the verified history, in the history.csv layout."""
    raw = pd.read_csv(path, low_memory=False)
    raw = raw[raw.Season.astype(str) > after_season].dropna(subset=["FTHG", "FTAG", "FTR"])
    out = pd.DataFrame({"date": pd.to_datetime(raw.Date, dayfirst=True, format="mixed").dt.normalize(),
                        "home_team_id": raw.HomeTeam.map(team_id), "away_team_id": raw.AwayTeam.map(team_id),
                        "home_goals": raw.FTHG.astype(int), "away_goals": raw.FTAG.astype(int),
                        "result_label": raw.FTR, "season": raw.Season.astype(str),
                        **{c: pd.to_numeric(raw[c], errors="coerce") for c in PRE_CLOSING}})
    out["match_id"] = out.season.str[:4] + "_" + out.home_team_id + "_VS_" + out.away_team_id
    if out.match_id.duplicated().any():
        raise ValueError("Duplicate current-season fixtures in Football-Data")
    return out.reset_index(drop=True)


def rating_history() -> pd.DataFrame:
    history = pd.read_csv(HISTORY_PATH, parse_dates=["date"])
    current = current_season_matches(after_season=history.season.max())
    return pd.concat([history, current], ignore_index=True).sort_values(["date", "match_id"], kind="stable")


def odds_elo_diffs(matches: pd.DataFrame) -> pd.Series:
    """Pre-match odds_elo_diff per match_id; rows without valid pre-closing odds get no update."""
    frame = matches.set_index("match_id")
    probs = pd.DataFrame(devig(frame[PRE_CLOSING].to_numpy(), "proportional"), index=frame.index, columns=PROB_COLS).dropna()
    return odds_elo(matches, probs, ODDS_ELO_K, ODDS_ELO_HOME).odds_elo_diff


class ScoreModel:
    def __init__(self, params: dict):
        self.params = params

    @classmethod
    def fit(cls, matches: pd.DataFrame, last_season: str) -> "ScoreModel":
        """Fits on FIRST_TRAIN_SEASON..last_season exactly as odds_elo_poisson_diag does."""
        x = odds_elo_diffs(matches).to_frame()
        train = matches.set_index("match_id")
        train = train[(train.season >= FIRST_TRAIN_SEASON) & (train.season <= last_season)]
        params, fitted = {"sides": {}}, {}
        for side in ["home_goals", "away_goals"]:
            model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.0, max_iter=1000))
            model.fit(x.loc[train.index], train[side])
            scaler, glm = model.steps[0][1], model.steps[1][1]
            params["sides"][side] = {"mean": float(scaler.mean_[0]), "scale": float(scaler.scale_[0]),
                                     "coef": float(glm.coef_[0]), "intercept": float(glm.intercept_)}
            fitted[side] = model.predict(x.loc[train.index])
        y = train.result_label.map(LABELS).to_numpy()
        nll = lambda d: log_loss_per_match(score_matrix_1x2(fitted["home_goals"], fitted["away_goals"], d), y).mean()
        params["inflation"] = float(minimize_scalar(nll, bounds=(-0.5, 1.0), method="bounded").x)
        params["train_seasons"] = [FIRST_TRAIN_SEASON, last_season]
        params["n_train"] = int(len(train))
        return cls(params)

    def rates(self, odds_elo_diff) -> tuple:
        x = np.asarray(odds_elo_diff, dtype=float)
        out = []
        for side in ["home_goals", "away_goals"]:
            p = self.params["sides"][side]
            out.append(np.exp(p["intercept"] + p["coef"] * (x - p["mean"]) / p["scale"]))
        return tuple(out)

    def predict_proba(self, odds_elo_diff) -> np.ndarray:
        return score_matrix_1x2(*self.rates(odds_elo_diff), self.params["inflation"])

    def predict(self, odds_elo_diff) -> dict:
        """1X2, expected goal difference and P(over 2.5) from the same inflated score grid."""
        home, away = self.rates(odds_elo_diff)
        grid = score_grid(home, away, self.params["inflation"])
        goals = np.arange(MAX_GOALS + 1)
        margin = goals[:, None] - goals[None, :]
        total = goals[:, None] + goals[None, :]
        return {"probs": self.predict_proba(odds_elo_diff), "home_rate": home, "away_rate": away,
                "expected_goal_diff": (grid * margin).sum(axis=(1, 2)),
                "p_over_2_5": grid[:, total > 2].sum(axis=1)}

    def save(self, path: Path = MODEL_PATH) -> None:
        path.write_text(json.dumps(self.params, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path = MODEL_PATH) -> "ScoreModel":
        return cls(json.loads(path.read_text(encoding="utf-8")))


class OddsEloBook:
    """Odds-Elo differences for played matches (pre-match) and for any upcoming pairing."""

    def __init__(self, matches: pd.DataFrame = None):
        self.matches = rating_history() if matches is None else matches
        self.season = self.matches.season.max()
        self.played = odds_elo_diffs(self.matches)

    def match_diff(self, match_id: str) -> float:
        return float(self.played.loc[match_id])

    def fixture_diffs(self, pairs: list, date=None) -> np.ndarray:
        """Ratings after every played match; the fixtures themselves carry no odds, so never update."""
        date = pd.Timestamp(date) if date is not None else self.matches.date.max() + pd.Timedelta(days=1)
        rows = pd.DataFrame([{"date": date, "season": self.season, "home_team_id": h, "away_team_id": a,
                              "match_id": f"upcoming_{i}_{h}_VS_{a}"} for i, (h, a) in enumerate(pairs)])
        diffs = odds_elo_diffs(pd.concat([self.matches, rows], ignore_index=True))
        return diffs.loc[rows.match_id].to_numpy(float)


def main():
    parser = argparse.ArgumentParser(description="Fit and persist the production score model")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--last-season", default=None, help="last training season (default: last completed)")
    args = parser.parse_args()
    if not args.fit:
        parser.error("nothing to do; pass --fit")
    history = pd.read_csv(HISTORY_PATH, parse_dates=["date"])
    last = args.last_season or history.season.max()
    model = ScoreModel.fit(history, last)
    model.params |= {"fitted_at_utc": datetime.now(timezone.utc).isoformat(),
                     "history_sha256": hashlib.sha256(HISTORY_PATH.read_bytes()).hexdigest(),
                     "odds_elo": {"k": ODDS_ELO_K, "home_advantage": ODDS_ELO_HOME, "devig": "proportional", "odds": PRE_CLOSING},
                     "selection": "b2-09 (experiments/b2/results/b2-09-production-model_development.md)"}
    model.save()
    print(json.dumps(model.params, indent=2))


if __name__ == "__main__":
    main()
