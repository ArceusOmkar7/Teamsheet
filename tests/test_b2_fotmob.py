"""b2-17 FotMob xG ratings: causality (the harness leak probe cannot reach FotMob values), the 2020/21
start and missing xGOT. Toy fixtures only."""

from itertools import permutations

import numpy as np
import pandas as pd
import pytest

from experiments import b2_fotmob as fm


def _toy(seed=0):
    rng = np.random.default_rng(seed)
    rows, start = [], pd.Timestamp("2019-08-01")
    for s, season in enumerate(["2019-2020", "2020-2021", "2021-2022"]):
        for r, (home, away) in enumerate(permutations(["AAA", "BBB", "CCC", "DDD"], 2)):
            rows.append({"date": start + pd.Timedelta(days=365 * s + 7 * (r // 2)), "season": season,
                         "home_team_id": home, "away_team_id": away, "home_goals": rng.poisson(1.5),
                         "away_goals": rng.poisson(1.1), "match_id": f"{season}_{home}_{away}"})
    history = pd.DataFrame(rows)
    later = history[history.season >= fm.FIRST_SEASON]
    xg = pd.DataFrame(rng.uniform(0.2, 3.0, size=(len(later), 4)), index=later.match_id.rename("match_id"),
                      columns=["home_xg", "away_xg", "home_xgot", "away_xgot"])
    return history, xg


@pytest.fixture
def toy(monkeypatch):
    history, xg = _toy()
    monkeypatch.setattr(fm, "_xg", xg)
    return history, xg


def test_later_values_and_goals_do_not_change_earlier_ratings(toy, monkeypatch):
    history, xg = toy
    part = history[history.season >= fm.FIRST_SEASON]
    cutoff = part.date.iloc[len(part) * 2 // 3]
    earlier = part.match_id[part.date < cutoff]
    ratings = lambda: pd.concat([fm.fotmob_elo_covariate(kind, 20, 40)(history) for kind in ("xg", "xgot")], axis=1)
    base = ratings().loc[earlier]
    changed = xg.copy()
    changed.loc[part.match_id[part.date >= cutoff].to_numpy()] = 9.0
    monkeypatch.setattr(fm, "_xg", changed)
    history.loc[history.date >= cutoff, ["home_goals", "away_goals"]] = 9
    assert np.allclose(base.to_numpy(), ratings().loc[earlier].to_numpy())


def test_rating_starts_level_in_2020_21_and_ignores_earlier_seasons(toy):
    history, _ = toy
    out = fm.fotmob_elo_covariate("xg", 20, 40)(history)
    assert not out.index.isin(history.match_id[history.season < fm.FIRST_SEASON]).any()
    first_day = history[history.season == fm.FIRST_SEASON].date.min()
    first = history.match_id[(history.season == fm.FIRST_SEASON) & (history.date == first_day)]
    assert (out.loc[first, "fm_xg_elo_diff"] == 0).all()


def test_matches_without_a_value_never_move_the_rating(toy, monkeypatch):
    history, xg = toy
    gap = xg.copy()
    gap["home_xgot"] = np.nan  # one side missing is enough to skip the update
    monkeypatch.setattr(fm, "_xg", gap)
    out = fm.fotmob_elo_covariate("xgot", 20, 0)(history)
    assert (out.fm_xgot_elo_diff == 0).all()  # same four clubs every season, so no promotion reset either
    assert (fm.fotmob_elo_covariate("xg", 20, 0)(history).fm_xg_elo_diff != 0).any()
