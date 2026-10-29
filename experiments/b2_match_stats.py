"""Football-Data match statistics (2005/06+) as rolling team form and a shots-on-target Elo (b2-16).

Inputs: E0_*.csv up to 2025/26 in data/phase_b/raw and data/raw/football_data (the later directory
        wins, as in src/api/explorer.py; the in-progress season is left out so live ingestion cannot
        change these inputs) for shots, shots on target and corners; goals come from the
        harness history, so the leak probe's outcome overwrites reach them.
Outputs: form_covariate(history) -> 16 columns (home_/away_ x 8 stats) per match_id;
         sot_elo_covariate(k, home_advantage)(history) -> sot_elo_diff per match_id.
Decisions:
  - A team's form for a match is the mean of its last WINDOW league matches dated strictly before
    the match day, from the current and previous season only. Below WINDOW matches, the missing
    slots take a prior: for a club not in the previous season (promoted), the previous season's
    per-match means of the clubs that went down; for other clubs their previous-season matches
    already fill the window. 2005/06 has no previous season, so its early rows are NaN; no fit
    uses them (B2 score models train from 2007/08).
  - Missing statistics are never imputed: a history match without a full Football-Data row raises.
  - The harness leak probe overwrites only history columns, so tests/test_b2_match_stats.py checks
    that changing later matches' statistics leaves earlier features unchanged.
  - The SoT Elo moves toward each played match's home share of shots on target (0.5 if neither
    side has one), with the odds-Elo update rules (src/models/ratings.target_elo).
Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
import pandas as pd

from src.data_collection.historical_backfill import team_id
from src.models.ratings import target_elo
from src.utils.config import BASE_DIR

E0_DIRS = [BASE_DIR / "data/phase_b/raw", BASE_DIR / "data/raw/football_data"]
COLUMNS = {"HS": "home_shots", "AS": "away_shots", "HST": "home_sot", "AST": "away_sot",
           "HC": "home_corners", "AC": "away_corners"}
STATS = ["goals_for", "goals_against", "shots_for", "shots_against", "sot_for", "sot_against",
         "corners_for", "corners_against"]
WINDOW = 10
LAST_FILE = "E0_2526.csv"  # season codes sort chronologically (0506 ... 2526)
_stats = None  # depends only on the Football-Data files, never on harness outcomes


def e0_files() -> list:
    files = {}
    for folder in E0_DIRS:
        files.update({p.name: p for p in folder.glob("E0_*.csv") if p.name <= LAST_FILE})
    return [files[name] for name in sorted(files)]


def match_stats() -> pd.DataFrame:
    global _stats
    if _stats is None:
        frames = []
        for path in e0_files():
            raw = pd.read_csv(path, encoding="utf-8-sig").dropna(subset=["HomeTeam", "AwayTeam"])
            ids = f"20{path.name[3:5]}_" + raw.HomeTeam.map(team_id) + "_VS_" + raw.AwayTeam.map(team_id)
            frames.append(raw[list(COLUMNS)].rename(columns=COLUMNS).set_index(ids.rename("match_id")))
        _stats = pd.concat(frames)
        if _stats.index.duplicated().any():
            raise ValueError("Duplicate fixtures across Football-Data season files")
    return _stats


def team_matches(history: pd.DataFrame) -> pd.DataFrame:
    """One row per team per match (date, season, team, the eight STATS), from history + Football-Data."""
    missing = ~history.match_id.isin(match_stats().index)
    if missing.any():
        raise ValueError(f"No Football-Data statistics for {history.match_id[missing].tolist()[:5]}")
    m = history.set_index("match_id").join(match_stats())
    if m[list(COLUMNS.values())].isna().any().any():
        raise ValueError("Missing Football-Data statistics; nothing is imputed")
    sides = []
    for us, them in [("home", "away"), ("away", "home")]:
        sides.append(pd.DataFrame({
            "match_id": m.index, "date": m.date.to_numpy(), "season": m.season.to_numpy(),
            "team": m[f"{us}_team_id"].to_numpy(), "goals_for": m[f"{us}_goals"].to_numpy(),
            "goals_against": m[f"{them}_goals"].to_numpy(), "shots_for": m[f"{us}_shots"].to_numpy(),
            "shots_against": m[f"{them}_shots"].to_numpy(), "sot_for": m[f"{us}_sot"].to_numpy(),
            "sot_against": m[f"{them}_sot"].to_numpy(), "corners_for": m[f"{us}_corners"].to_numpy(),
            "corners_against": m[f"{them}_corners"].to_numpy()}))
    return pd.concat(sides, ignore_index=True).sort_values(["date", "match_id"], kind="stable")


def form_covariate(history: pd.DataFrame) -> pd.DataFrame:
    rows = team_matches(history)
    seasons = sorted(rows.season.unique())
    clubs = rows.groupby("season").team.agg(set).to_dict()
    priors = {}  # season -> per-match means of the previous season's relegated clubs
    for previous, season in zip(seasons, seasons[1:]):
        down = clubs[previous] - clubs[season]
        priors[season] = rows[(rows.season == previous) & rows.team.isin(down)][STATS].mean().to_numpy()
    rank = {season: i for i, season in enumerate(seasons)}
    form = {}
    for team, games in rows.groupby("team"):
        # Rows are date-sorted, so the eligible matches (earlier day, current or previous season)
        # are one contiguous slice; cumulative sums give each window total in O(1).
        dates, ranks = games.date.to_numpy(), games.season.map(rank).to_numpy()
        cums = np.vstack([np.zeros(len(STATS)), np.cumsum(games[STATS].to_numpy(float), axis=0)])
        for match_id, date, index in zip(games.match_id, dates, ranks):
            end = np.searchsorted(dates, date, side="left")
            start = max(np.searchsorted(ranks, max(index - 1, 0), side="left"), end - WINDOW)
            total = cums[end] - cums[start]
            if end - start < WINDOW:
                prior = priors.get(seasons[index], np.full(len(STATS), np.nan))
                promoted = index == 0 or team not in clubs[seasons[index - 1]]
                total = total + (WINDOW - (end - start)) * (prior if promoted else np.nan)
            form[(match_id, team)] = total / WINDOW
    out = {}
    for side in ["home", "away"]:
        keys = zip(history.match_id, history[f"{side}_team_id"])
        out.update({f"{side}_{s}": col for s, col in zip(STATS, np.array([form[k] for k in keys]).T)})
    return pd.DataFrame(out, index=history.match_id)


def sot_elo_covariate(k: float, home_advantage: float):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        s = match_stats().loc[history.match_id]
        total = s.home_sot + s.away_sot
        share = np.where(total > 0, s.home_sot / total.where(total > 0, 1), 0.5)
        target = dict(zip(history.match_id, share))
        return target_elo(history, target, k, home_advantage).rename(columns={"elo_diff": "sot_elo_diff"})
    return covariate
