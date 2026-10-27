"""Rating tests: the pi-rating paper's worked example and causality; toy data, never training data."""

from itertools import permutations

import numpy as np
import pandas as pd
import pytest

from src.models import ratings


def test_pi_update_reproduces_constantinou_fenton_worked_example():
    # Section 2.4: alpha {H 1.6, A 0.4} beats beta {H 0.3, A -1.2} 4-1 with lambda 0.1, gamma 0.3.
    assert ratings.pi_expected(1.6) - ratings.pi_expected(-1.2) == pytest.approx(3.9264, abs=1e-4)
    home, away = ratings.pi_update({"H": 1.6, "A": 0.4}, {"H": 0.3, "A": -1.2}, 4, 1, lam=0.1, gamma=0.3)
    assert (home["H"], home["A"]) == pytest.approx((1.5145, 0.3743), abs=1e-4)
    assert (away["A"], away["H"]) == pytest.approx((-1.1145, 0.3256), abs=1e-4)


def _toy(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for r, (h, a) in enumerate(permutations(["AAA", "BBB", "CCC", "DDD"], 2)):
        hg, ag = rng.poisson(1.5), rng.poisson(1.1)
        rows.append({"date": pd.Timestamp("2020-08-01") + pd.Timedelta(days=7 * r), "season": "2020-2021",
                     "match_id": f"m{r}", "home_team_id": h, "away_team_id": a, "home_goals": hg, "away_goals": ag})
    return pd.DataFrame(rows)


def test_ratings_ignore_the_match_being_forecast_and_later_matches():
    m = _toy()
    probs = pd.DataFrame({"p_home": 0.5, "p_draw": 0.25, "p_away": 0.25}, index=m.match_id)
    base_pi, base_odds = ratings.pi_ratings(m), ratings.odds_elo(m, probs, k=40)
    changed = m.copy()
    changed.loc[6:, ["home_goals", "away_goals"]] = [9, 0]
    changed_probs = probs.copy()
    changed_probs.iloc[6:] = [0.9, 0.05, 0.05]
    assert np.allclose(ratings.pi_ratings(changed).iloc[:7], base_pi.iloc[:7])
    assert np.allclose(ratings.odds_elo(m, changed_probs, k=40).iloc[:7], base_odds.iloc[:7])
    assert not np.allclose(ratings.pi_ratings(changed).iloc[7:], base_pi.iloc[7:])


def test_odds_elo_moves_toward_the_market_and_skips_missing_odds():
    m = _toy().iloc[:2]
    strong = pd.DataFrame({"p_home": [0.8], "p_draw": [0.15], "p_away": [0.05]}, index=["m0"])
    out = ratings.odds_elo(m, strong, k=40, home_advantage=0)
    assert out.loc["m0", "odds_elo_diff"] == 0  # first match: equal ratings
    second = ratings.odds_elo(m.assign(date=[m.date[0], m.date[0] + pd.Timedelta(days=1)]), strong, k=40, home_advantage=0)
    assert second.loc["m1", "odds_elo_diff"] != 0
    assert ratings.odds_elo(m, strong.iloc[:0], k=40).odds_elo_diff.eq(0).all()  # no odds, no updates


def test_xg_expected_score_handles_zero_rates_and_symmetry():
    assert ratings.xg_expected_score(0.0, 0.0) == pytest.approx(0.5)
    assert ratings.xg_expected_score(1.0, 0.0) == pytest.approx(1 - 0.5 * np.exp(-1.0))
    assert ratings.xg_expected_score(1.3, 0.7) + ratings.xg_expected_score(0.7, 1.3) == pytest.approx(1.0)


def test_xg_elo_skips_matches_without_xg():
    m = _toy().assign(home_xg=np.nan, away_xg=np.nan)
    assert ratings.xg_elo(m, k=40).xg_elo_diff.eq(0).all()
    m.loc[0, ["home_xg", "away_xg"]] = [3.0, 0.2]
    assert ratings.xg_elo(m, k=40, home_advantage=0).loc["m1", "xg_elo_diff"] > 0  # AAA rose after m0
