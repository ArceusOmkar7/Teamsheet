"""
src/models/score_model.py
=========================
Production match model: Poisson score matrix on the odds-derived Elo and a shots-on-target Elo
(b2-08 score model, chosen in b2-09; shots-on-target Elo added in b2-16).

Inputs:  data/phase_b/history.csv (verified 2005/06-2025/26 results and Bet365 pre-closing odds,
         python -m src.data_collection.historical_backfill) plus the current season's played matches
         from data/raw/football_data/combined_football_data.csv (daily ingestion); shots on target
         (HST/AST) for history matches from the Football-Data E0 season files in data/phase_b/raw and
         data/raw/football_data (the later directory wins).
Outputs: models/score_model.json (GLM coefficients, diagonal inflation, training seasons, input
         hash) and per-fixture goal rates, 1X2, expected goal difference and P(over 2.5).

Design decisions:
  - Identical to the pre-registered forecaster odds_elo_poisson_sot_elo: odds Elo k 120, home 0 from
    proportional de-vigged pre-closing odds, and an Elo moved toward each played match's home share
    of shots on target (0.5 if neither side has one), k 40, home 0 (src/models/ratings.py); home and
    away goals as Poisson GLMs on the standardised odds_elo_diff and sot_elo_diff; draws scaled by
    1 + inflation, fitted by 1X2 likelihood and bounded to [-0.5, 1]. Development 2010/11-2024/25:
    -0.0013 [-0.0025, -0.0001] log loss against the odds-Elo-only model of b2-09
    (experiments/b2/results/b2-16-match-stats_development.md); adopted by the user on 29 Oct 2026.
  - Fitted once on 2007/08 up to the last completed season and persisted; never refit mid-season.
  - Ratings use every played match's own pre-closing odds and shots on target only after it is
    played; an upcoming fixture's odds are never an input. A match without valid odds does not move
    the odds Elo, and one without both shot-on-target counts does not move the shots-on-target Elo.

Run: python -m src.models.score_model --fit
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from functools import lru_cache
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
from src.models.ratings import odds_elo, target_elo
from src.utils.config import BASE_DIR, MODELS_DIR, RAW_FOOTBALL_DATA_DIR

HISTORY_PATH = OUT_DIR / "history.csv"
CURRENT_PATH = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
MODEL_PATH = MODELS_DIR / "score_model.json"
E0_DIRS = [BASE_DIR / "data/phase_b/raw", RAW_FOOTBALL_DATA_DIR]
ODDS_ELO_K, ODDS_ELO_HOME = 120, 0
SOT_ELO_K, SOT_ELO_HOME = 40, 0  # chosen on 2008/09-2009/10 (experiments/b2/results/b2-16-sot-elo-tuning.json)
COVARIATES = ["odds_elo_diff", "sot_elo_diff"]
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
                        **{c: pd.to_numeric(raw[c], errors="coerce") for c in PRE_CLOSING},
                        "home_sot": pd.to_numeric(raw.HST, errors="coerce"),
                        "away_sot": pd.to_numeric(raw.AST, errors="coerce")})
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


@lru_cache(maxsize=1)
def e0_shots_on_target() -> pd.DataFrame:
    """home_sot/away_sot per match_id from every Football-Data E0 season file (read once per process)."""
    files = {}
    for folder in E0_DIRS:
        files.update({p.name: p for p in folder.glob("E0_*.csv")})
    frames = []
    for name in sorted(files):
        raw = pd.read_csv(files[name], encoding="utf-8-sig").dropna(subset=["HomeTeam", "AwayTeam"])
        ids = f"20{name[3:5]}_" + raw.HomeTeam.map(team_id) + "_VS_" + raw.AwayTeam.map(team_id)
        frames.append(pd.DataFrame({"home_sot": pd.to_numeric(raw.HST, errors="coerce").to_numpy(),
                                    "away_sot": pd.to_numeric(raw.AST, errors="coerce").to_numpy()},
                                   index=ids.rename("match_id")))
    out = pd.concat(frames)
    if out.index.duplicated().any():
        raise ValueError("Duplicate fixtures across Football-Data season files")
    return out


def sot_elo_diffs(matches: pd.DataFrame) -> pd.Series:
    """Pre-match sot_elo_diff per match_id. Shots on target come from the matches' own columns
    (current season) where present, else the E0 season files; a match without both counts gets no update."""
    frame = matches.set_index("match_id")
    sot = e0_shots_on_target().reindex(frame.index)
    if "home_sot" in frame:
        sot = frame[["home_sot", "away_sot"]].combine_first(sot)
    sot = sot.dropna()
    total = sot.home_sot + sot.away_sot
    share = np.where(total > 0, sot.home_sot / total.where(total > 0, 1), 0.5)
    return target_elo(matches, dict(zip(sot.index, share)), SOT_ELO_K, SOT_ELO_HOME).elo_diff.rename("sot_elo_diff")


def covariate_frame(matches: pd.DataFrame) -> pd.DataFrame:
    """COVARIATES per match_id, pre-match."""
    return pd.concat([odds_elo_diffs(matches), sot_elo_diffs(matches)], axis=1)[COVARIATES]


class ScoreModel:
    def __init__(self, params: dict):
        self.params = params

    @classmethod
    def fit(cls, matches: pd.DataFrame, last_season: str, covariates: list = COVARIATES) -> "ScoreModel":
        """Fits on FIRST_TRAIN_SEASON..last_season exactly as odds_elo_poisson_sot_elo does
        (with covariates=["odds_elo_diff"], as odds_elo_poisson_diag does)."""
        x = covariate_frame(matches)[list(covariates)]
        train = matches.set_index("match_id")
        train = train[(train.season >= FIRST_TRAIN_SEASON) & (train.season <= last_season)]
        params, fitted = {"covariates": list(covariates), "sides": {}}, {}
        for side in ["home_goals", "away_goals"]:
            model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.0, max_iter=1000))
            model.fit(x.loc[train.index], train[side])
            scaler, glm = model.steps[0][1], model.steps[1][1]
            params["sides"][side] = {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                                     "coef": glm.coef_.tolist(), "intercept": float(glm.intercept_)}
            fitted[side] = model.predict(x.loc[train.index])
        y = train.result_label.map(LABELS).to_numpy()
        nll = lambda d: log_loss_per_match(score_matrix_1x2(fitted["home_goals"], fitted["away_goals"], d), y).mean()
        params["inflation"] = float(minimize_scalar(nll, bounds=(-0.5, 1.0), method="bounded").x)
        params["train_seasons"] = [FIRST_TRAIN_SEASON, last_season]
        params["n_train"] = int(len(train))
        return cls(params)

    def rates(self, x) -> tuple:
        """x: one row per match, columns in params["covariates"] order."""
        x = np.asarray(x, dtype=float)
        out = []
        for side in ["home_goals", "away_goals"]:
            p = self.params["sides"][side]
            z = (x - np.asarray(p["mean"])) / np.asarray(p["scale"])
            out.append(np.exp(z @ np.asarray(p["coef"]) + p["intercept"]))
        return tuple(out)

    def predict_proba(self, x) -> np.ndarray:
        return score_matrix_1x2(*self.rates(x), self.params["inflation"])

    def predict(self, x) -> dict:
        """1X2, expected goal difference and P(over 2.5) from the same inflated score grid."""
        home, away = self.rates(x)
        grid = score_grid(home, away, self.params["inflation"])
        goals = np.arange(MAX_GOALS + 1)
        margin = goals[:, None] - goals[None, :]
        total = goals[:, None] + goals[None, :]
        return {"probs": self.predict_proba(x), "home_rate": home, "away_rate": away,
                "expected_goal_diff": (grid * margin).sum(axis=(1, 2)),
                "p_over_2_5": grid[:, total > 2].sum(axis=1)}

    def save(self, path: Path = MODEL_PATH) -> None:
        path.write_text(json.dumps(self.params, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path = MODEL_PATH) -> "ScoreModel":
        params = json.loads(path.read_text(encoding="utf-8"))
        if params.get("covariates") != COVARIATES:
            raise ValueError(f"{path} was fitted on {params.get('covariates', ['odds_elo_diff'])}, not {COVARIATES}; "
                             "refit with python -m src.models.score_model --fit")
        return cls(params)


class OddsEloBook:
    """Rating differences (COVARIATES) for played matches (pre-match) and for any upcoming pairing."""

    def __init__(self, matches: pd.DataFrame = None):
        self.matches = rating_history() if matches is None else matches
        self.season = self.matches.season.max()
        self.played_covariates = covariate_frame(self.matches)
        self.played = self.played_covariates.odds_elo_diff

    def match_diff(self, match_id: str) -> float:
        return float(self.played.loc[match_id])

    def fixture_diffs(self, pairs: list, date=None) -> np.ndarray:
        """COVARIATES per pairing after every played match; the fixtures carry no odds or shots, so never update."""
        date = pd.Timestamp(date) if date is not None else self.matches.date.max() + pd.Timedelta(days=1)
        rows = pd.DataFrame([{"date": date, "season": self.season, "home_team_id": h, "away_team_id": a,
                              "match_id": f"upcoming_{i}_{h}_VS_{a}"} for i, (h, a) in enumerate(pairs)])
        diffs = covariate_frame(pd.concat([self.matches, rows], ignore_index=True))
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
                     "sot_elo": {"k": SOT_ELO_K, "home_advantage": SOT_ELO_HOME, "shots_on_target": ["HST", "AST"]},
                     "selection": "b2-09 score model with the b2-16 shots-on-target Elo "
                                  "(experiments/b2/results/b2-16-match-stats_development.md)"}
    model.save()
    print(json.dumps(model.params, indent=2))


if __name__ == "__main__":
    main()
