"""Context covariates for Phase B2 experiments b2-10 and b2-11.

Inputs: Phase B history rows (dates, clubs, goals, Bet365 pre-closing odds); raw Football-Data
        season files in data/phase_b/raw for referees.
Outputs: covariate(history) -> DataFrame indexed by match_id, for every history row.
Decisions:
  - no_crowd: matches from the 2019/20 restart (found as the largest gap between 2019/20 match
    dates) to the end of 2020/21, when grounds were closed. Partial crowds late in 2020/21 are
    ignored.
  - Match importance: before each match date, the rest of the season is simulated 2,000 times with
    Poisson goals whose rates come from odds-Elo ratings on that date (target_elo snapshots) and
    GLMs fitted on earlier seasons only, starting from the actual table. A club's importance is
    |P(title | win) - P(title | loss)| + the same for top four and for relegation (18th-20th).
    Fewer than 20 simulated wins or losses gives importance 0. Ties break on goal difference,
    then at random. Seeds depend only on season and date, so earlier forecasts are reproducible.
  - Cached per season on the content of the history up to that season (as walk_forward does), so
    altered inputs always recompute.
Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.models.devig import devig
from src.models.ratings import odds_elo

N_SIMS = 2000
MIN_SIDE = 20
FIRST_IMPORTANCE_SEASON = "2007-2008"
_importance_cache = {}


def no_crowd_covariate(history: pd.DataFrame) -> pd.DataFrame:
    dates = history.loc[history.season == "2019-2020", "date"].drop_duplicates().sort_values()
    if len(dates) < 2:  # history ends before the closed-doors period
        return pd.DataFrame({"no_crowd": 0.0}, index=history.match_id)
    restart = dates.loc[dates.diff().idxmax()]
    closed = (history.date >= restart) & (history.season <= "2020-2021")
    return pd.DataFrame({"no_crowd": closed.astype(float).to_numpy()}, index=history.match_id)


def _odds_elo_with_snapshots(history: pd.DataFrame):
    frame = history.set_index("match_id")
    probs = pd.DataFrame(devig(frame[["B365H", "B365D", "B365A"]].to_numpy(), "proportional"),
                         index=frame.index, columns=["p_home", "p_draw", "p_away"]).dropna()
    snapshots = {}
    diffs = odds_elo(history, probs, 120, 0, snapshots).odds_elo_diff
    return diffs, snapshots


def _rate_model(train: pd.DataFrame, diffs: pd.Series):
    x = diffs.loc[train.match_id].to_frame()
    models = [make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.0, max_iter=1000)).fit(x, train[side])
              for side in ["home_goals", "away_goals"]]
    return lambda d: [m.predict(pd.DataFrame({"odds_elo_diff": d})) for m in models]


def _season_importance(rows: pd.DataFrame, rates, snapshots: dict, season_seed: int) -> dict:
    rows = rows.sort_values(["date", "match_id"], kind="stable").reset_index(drop=True)
    teams = sorted(set(rows.home_team_id) | set(rows.away_team_id))
    col = {t: i for i, t in enumerate(teams)}
    home_idx, away_idx = rows.home_team_id.map(col).to_numpy(), rows.away_team_id.map(col).to_numpy()
    points, goal_diff = np.zeros(len(teams)), np.zeros(len(teams))
    out = {}
    for date, day in rows.groupby("date", sort=True):
        remaining = rows.index[rows.date >= date]
        rating = snapshots[date]
        diff = np.array([rating(rows.home_team_id[i]) - rating(rows.away_team_id[i]) for i in remaining])
        lam_home, lam_away = rates(diff)
        rng = np.random.default_rng([season_seed, date.toordinal()])
        gh, ga = rng.poisson(lam_home, (N_SIMS, len(remaining))), rng.poisson(lam_away, (N_SIMS, len(remaining)))
        inc_h = np.zeros((len(remaining), len(teams)))
        inc_a = np.zeros((len(remaining), len(teams)))
        inc_h[np.arange(len(remaining)), home_idx[remaining]] = 1
        inc_a[np.arange(len(remaining)), away_idx[remaining]] = 1
        pts = points + (3 * (gh > ga) + (gh == ga)) @ inc_h + (3 * (ga > gh) + (gh == ga)) @ inc_a
        gd = goal_diff + (gh - ga) @ inc_h + (ga - gh) @ inc_a
        key = pts * 1000 + gd + rng.random(pts.shape) * 0.5
        rank = (-key).argsort(axis=1).argsort(axis=1) + 1
        targets = [rank == 1, rank <= 4, rank >= len(teams) - 2]
        for j, i in enumerate(day.index):  # today's matches are the first columns of `remaining`
            assert remaining[j] == i
            for side, team, win, loss in [("home", home_idx[i], gh[:, j] > ga[:, j], gh[:, j] < ga[:, j]),
                                          ("away", away_idx[i], ga[:, j] > gh[:, j], ga[:, j] < gh[:, j])]:
                if win.sum() < MIN_SIDE or loss.sum() < MIN_SIDE:
                    value = 0.0
                else:
                    value = float(sum(abs(t[win, team].mean() - t[loss, team].mean()) for t in targets))
                out.setdefault(rows.match_id[i], {})[f"imp_{side}"] = value
        for i in day.index:  # the day's actual results enter the table afterwards
            h, a, hg, ag = home_idx[i], away_idx[i], rows.home_goals[i], rows.away_goals[i]
            points[h] += 3 * (hg > ag) + (hg == ag)
            points[a] += 3 * (ag > hg) + (hg == ag)
            goal_diff[h] += hg - ag
            goal_diff[a] += ag - hg
    return out


def importance_covariate(history: pd.DataFrame) -> pd.DataFrame:
    """imp_home, imp_away for every row; seasons before FIRST_IMPORTANCE_SEASON get 0."""
    history = history.sort_values(["date", "match_id"], kind="stable")
    diffs, snapshots = _odds_elo_with_snapshots(history)
    result = pd.DataFrame(0.0, index=history.match_id, columns=["imp_home", "imp_away"])
    for season in sorted(history.season.unique()):
        if season < FIRST_IMPORTANCE_SEASON:
            continue
        prefix = history[history.season <= season]
        key = (season, int(pd.util.hash_pandas_object(prefix, index=False).sum()))
        if key not in _importance_cache:
            rates = _rate_model(history[history.season < season], diffs)
            _importance_cache[key] = _season_importance(history[history.season == season], rates, snapshots,
                                                        int(season[:4]))
        values = pd.DataFrame.from_dict(_importance_cache[key], orient="index")
        result.loc[values.index, ["imp_home", "imp_away"]] = values[["imp_home", "imp_away"]].to_numpy()
    return result
