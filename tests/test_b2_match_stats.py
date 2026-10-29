"""b2-16 match-statistic features: causality (the harness leak probe cannot reach Football-Data
statistics), the promoted-club prior and missing-data handling. Toy fixtures only."""

from itertools import permutations

import numpy as np
import pandas as pd
import pytest

from experiments import b2_match_stats as ms


def _toy(seed=0):
    """Three seasons of 4 clubs; DDD goes down after season 2 and EEE comes up."""
    rng = np.random.default_rng(seed)
    rows, start = [], pd.Timestamp("2007-08-01")
    for s, (season, clubs) in enumerate([("2007-2008", "ABCD"), ("2008-2009", "ABCD"), ("2009-2010", "ABCE")]):
        for r, (home, away) in enumerate(permutations([c * 3 for c in clubs], 2)):
            hg, ag = rng.poisson(1.5), rng.poisson(1.1)
            rows.append({"date": start + pd.Timedelta(days=365 * s + 7 * (r // 2)), "season": season,
                         "home_team_id": home, "away_team_id": away, "home_goals": hg, "away_goals": ag,
                         "match_id": f"{season}_{home}_{away}"})
    history = pd.DataFrame(rows)
    stats = pd.DataFrame(rng.integers(0, 20, size=(len(history), 6)), columns=list(ms.COLUMNS.values()),
                         index=history.match_id.rename("match_id")).astype(float)
    return history, stats


@pytest.fixture
def toy(monkeypatch):
    history, stats = _toy()
    monkeypatch.setattr(ms, "_stats", stats)
    return history, stats


def test_later_statistics_and_goals_do_not_change_earlier_features(toy, monkeypatch):
    history, stats = toy
    cutoff = history.date.iloc[len(history) * 2 // 3]
    earlier = history.match_id[history.date < cutoff]
    features = lambda: pd.concat([ms.form_covariate(history), ms.sot_elo_covariate(40, 20)(history)], axis=1)
    base = features().loc[earlier]
    later = history.date >= cutoff
    changed = stats.copy()
    changed.loc[later.to_numpy()] = 99.0
    monkeypatch.setattr(ms, "_stats", changed)
    history.loc[later, ["home_goals", "away_goals"]] = 9
    assert np.allclose(base.to_numpy(), features().loc[earlier].to_numpy(), equal_nan=True)


def test_promoted_club_starts_from_the_relegated_clubs_previous_season(toy):
    history, stats = toy
    form = ms.form_covariate(history)
    season = history[history.season == "2009-2010"]
    first = season[(season.home_team_id == "EEE") | (season.away_team_id == "EEE")].iloc[0]
    side = "home" if first.home_team_id == "EEE" else "away"
    rows = ms.team_matches(history)
    prior = rows[(rows.season == "2008-2009") & (rows.team == "DDD")][ms.STATS].mean()
    assert np.allclose(form.loc[first.match_id, [f"{side}_{s}" for s in ms.STATS]], prior)
    assert form.loc[history.match_id[history.season == "2007-2008"].iloc[0]].isna().all()  # no prior season


def test_missing_statistics_raise(toy, monkeypatch):
    history, stats = toy
    monkeypatch.setattr(ms, "_stats", stats.drop(index=stats.index[5]))
    with pytest.raises(ValueError, match="No Football-Data statistics"):
        ms.form_covariate(history)
