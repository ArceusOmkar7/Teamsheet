"""Fitted player ratings for Phase B2 experiment b2-12 (Arntzen & Hvattum style).

Inputs: Phase B history (Understat team xG per match, 2014/15+); starting XIs from Understat player
        logs (data/raw/stats/understat_player_match_logs_raw.csv, position != 'Sub', 2020/21+)
        joined to matches through data/raw/stats/understat_matches_raw.csv.
Outputs: covariate(history) -> player_rating_diff per match_id (home XI minus away XI).
Decisions:
  - Ratings are a ridge regression of each match's home xG minus away xG on +1 (home starter) /
    -1 (away starter) indicators with an intercept, the penalty chosen by generalised cross-
    validation on the training matches only (RidgeCV, alphas 10^0..10^4).
  - Walk-forward by season: a match in season S uses ratings fitted on 2020/21..S-1, so no rating
    has seen the match or its season. Players without a rating count as 0.
  - confirmed = the match's actual starting XI (known about an hour before kick-off);
    expected = each club's starting XI in its previous match in the data (known a day ahead).
    A club with no earlier match in the data (promoted clubs' first game) gets an empty XI.
  - xG comes from the history frame, so the harness leak probe's overwrites reach the ratings.
Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV

from src.data_collection.historical_backfill import team_id
from src.utils.config import RAW_STATS_DIR

FIRST_LINEUP_SEASON = "2020-2021"
_lineups = None


def lineups() -> pd.DataFrame:
    """One row per match: match_id, date, home/away team ids and starter tuples."""
    global _lineups
    if _lineups is None:
        logs = pd.read_csv(RAW_STATS_DIR / "understat_player_match_logs_raw.csv",
                           usecols=["game_id", "team", "player_id", "position"])
        games = pd.read_csv(RAW_STATS_DIR / "understat_matches_raw.csv",
                            usecols=["game_id", "season", "date", "home_team", "away_team"]).dropna(subset=["game_id"])
        games["game_id"] = games.game_id.astype(int)
        games = games.drop_duplicates("game_id")
        start = logs[logs.position != "Sub"].merge(games, on="game_id")
        side = np.where(start.team == start.home_team, "home", np.where(start.team == start.away_team, "away", None))
        if (side == None).any():  # noqa: E711
            raise ValueError("Understat starter rows whose club is neither home nor away")
        start["side"] = side
        xi = start.groupby(["game_id", "side"]).player_id.apply(lambda p: tuple(sorted(p))).unstack()
        games = games.set_index("game_id").loc[xi.index]
        year = (games.season.astype(int) // 100 + 2000).astype(str)  # Understat 2021 = 2020/21
        out = pd.DataFrame({"match_id": year + "_" + games.home_team.map(team_id) + "_VS_" + games.away_team.map(team_id),
                            "date": pd.to_datetime(games.date).dt.normalize(),
                            "home_team_id": games.home_team.map(team_id), "away_team_id": games.away_team.map(team_id),
                            "home_xi": xi.home, "away_xi": xi.away})
        if out.match_id.duplicated().any() or out[["home_xi", "away_xi"]].map(len).ne(11).any().any():
            raise ValueError("Understat lineups must give 11 starters per club and one row per match")
        _lineups = out.set_index("match_id")
    return _lineups


def expected_xis(table: pd.DataFrame) -> pd.DataFrame:
    """Each club's starting XI from its previous match in the data."""
    last, rows = {}, []
    for match_id, m in table.sort_values("date", kind="stable").iterrows():
        rows.append((match_id, last.get(m.home_team_id, ()), last.get(m.away_team_id, ())))
        last[m.home_team_id], last[m.away_team_id] = m.home_xi, m.away_xi
    return pd.DataFrame(rows, columns=["match_id", "home_xi", "away_xi"]).set_index("match_id")


def fit_ratings(train: pd.DataFrame) -> dict:
    players = sorted({p for xi in pd.concat([train.home_xi, train.away_xi]) for p in xi})
    col = {p: i for i, p in enumerate(players)}
    X = np.zeros((len(train), len(players)))
    for row, (home, away) in enumerate(zip(train.home_xi, train.away_xi)):
        X[row, [col[p] for p in home]] = 1.0
        X[row, [col[p] for p in away]] = -1.0
    model = RidgeCV(alphas=np.logspace(0, 4, 9), fit_intercept=True).fit(X, train.xg_diff)
    return dict(zip(players, model.coef_))


def player_rating_covariate(kind: str):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        table = lineups()
        xis = table[["home_xi", "away_xi"]] if kind == "confirmed" else expected_xis(table)
        observed = history.set_index("match_id")
        out = pd.Series(0.0, index=history.match_id, name="player_rating_diff")
        seasons = sorted(s for s in observed.season.unique() if s > FIRST_LINEUP_SEASON)
        for season in seasons:
            train = observed[(observed.season >= FIRST_LINEUP_SEASON) & (observed.season < season)]
            train = train[train.home_xg.notna() & train.away_xg.notna() & train.index.isin(table.index)]
            train = table.loc[train.index, ["home_xi", "away_xi"]].assign(xg_diff=train.home_xg - train.away_xg)
            ratings = fit_ratings(train)
            target = observed.index[(observed.season == season) & observed.index.isin(xis.index)]
            out.loc[target] = [sum(ratings.get(p, 0.0) for p in h) - sum(ratings.get(p, 0.0) for p in a)
                               for h, a in zip(xis.loc[target, "home_xi"], xis.loc[target, "away_xi"])]
        return out.to_frame()
    return covariate
