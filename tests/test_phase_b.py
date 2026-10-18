"""Phase B integrity/numerical tests; toy arrays here are tests, never training data."""

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import check_grad
from scipy.stats import poisson

from src.data_collection.historical_backfill import merge_xg, normalize_results, team_id
from src.models.phase_b_models import (
    MarketResidual, OrdinalLogit, _objective, elo_features, fit_strengths, outcome_probs, strength_forecasts,
)
from src.utils.config import DATA_DIR


def test_unknown_clubs_are_not_fuzzy_matched():
    assert team_id("Blackpool") == "BPL"
    assert team_id("Huddersfield") == "HUD"
    with pytest.raises(ValueError, match="Unmapped"):
        team_id("Arsenel")


@pytest.fixture
def real_season():
    path = DATA_DIR / "phase_b/raw/E0_0506.csv"
    if not path.exists():
        pytest.skip("Run historical_backfill to enable local real-source integration tests")
    return pd.read_csv(path)


def test_real_season_is_complete_and_duplicates_fail(real_season):
    assert len(normalize_results(real_season, 2005)) == 380
    with pytest.raises(ValueError, match="unique"):
        normalize_results(pd.concat([real_season, real_season.iloc[:1]]), 2005)


def test_real_season_rejects_score_and_odds_corruption(real_season):
    changed = real_season.copy()
    changed.loc[0, "FTR"] = "X"
    with pytest.raises(ValueError, match="disagree"):
        normalize_results(changed, 2005)
    changed = real_season.copy()
    changed.loc[0, "B365H"] = -1
    with pytest.raises(ValueError, match="odds"):
        normalize_results(changed, 2005)


def test_xg_join_rejects_date_score_and_duplicate_mismatches():
    # Deliberately tiny unit fixture; no values are exported to the project dataset.
    results = pd.DataFrame([dict(match_id="unit", season="2020-2021", date=pd.Timestamp("2020-09-12"),
                                 home_team_id="FUL", away_team_id="ARS", home_goals=0, away_goals=3)])
    source = pd.DataFrame([dict(season_id=2020, date="2020-09-12", home_team="Fulham", away_team="Arsenal",
                               home_goals=0, away_goals=3, home_xg=0.1, away_xg=2.1, is_result=True)])
    assert merge_xg(results, source).home_xg.iloc[0] == 0.1
    disputed = merge_xg(results, source.assign(date="2020-09-13"))
    assert pd.isna(disputed.home_xg.iloc[0])
    assert disputed.xg_rejection_reason.iloc[0] == "provider_date_disagreement"
    changed = source.assign(home_goals=1)
    with pytest.raises(ValueError, match="mismatch"):
        merge_xg(results, changed)
    with pytest.raises(pd.errors.MergeError):
        merge_xg(results, pd.concat([source, source]))


def test_dc_zero_is_poisson_and_correction_conserves_mass():
    lh, la = 1.7, 1.2
    g = np.arange(40)
    grid = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    expected = [np.tril(grid, -1).sum(), np.trace(grid), np.triu(grid, 1).sum()]
    np.testing.assert_allclose(outcome_probs(lh, la), expected, atol=1e-12)
    corrected = outcome_probs(lh, la, -0.1)
    assert corrected[1] > expected[1]
    assert corrected.sum() == pytest.approx(1)
    with pytest.raises(ValueError, match="Non-positive"):
        outcome_probs(4, 4, 0.2)


@pytest.mark.parametrize("dc", [False, True])
def test_strength_likelihood_gradient(dc):
    h, a = np.array([0, 1, 0, 1, 0]), np.array([1, 0, 1, 0, 1])
    gh, ga = np.array([0., 0., 1., 1., 3.]), np.array([0., 1., 0., 1., 2.])
    theta = np.r_[0.1, -0.1, 0.2, -0.2, 0.15, 0.2, [-0.08] if dc else []]
    args = (h, a, gh, ga, np.array([.2, .4, .6, .8, 1.]), 2, dc)
    assert check_grad(lambda t: _objective(t, *args)[0], lambda t: _objective(t, *args)[1], theta) < 1e-5


def test_fits_refuse_future_or_same_day_results():
    frame = pd.DataFrame({"date": [pd.Timestamp("2024-01-01")]})
    with pytest.raises(ValueError, match="strictly before"):
        fit_strengths(frame, pd.Timestamp("2024-01-01"), 0.004)


def test_real_dc_fit_does_not_falsely_converge_at_initialization():
    path = DATA_DIR / "phase_b/history.csv"
    if not path.exists():
        pytest.skip("Requires verified historical sources")
    matches = pd.read_csv(path, parse_dates=["date"])
    ref = pd.Timestamp("2022-08-05")
    train = matches[(matches.date < ref) & (matches.date >= ref - pd.Timedelta(days=1095))]
    idx, theta = fit_strengths(train, ref, .001, dc=True)
    gh, ga = train[["home_goals", "away_goals"]].to_numpy(float).T
    weights = np.exp(-.001 * (ref - train.date).dt.days.to_numpy())
    _, gradient = _objective(theta, train.home_team_id.map(idx).to_numpy(), train.away_team_id.map(idx).to_numpy(),
                             gh, ga, weights, len(idx), True)
    assert np.abs(gradient).max() < .1


def test_future_result_changes_do_not_change_prior_elo():
    rows = pd.DataFrame({"match_id": ["a", "b", "c"], "season": ["2020-2021"] * 3,
                         "date": pd.to_datetime(["2020-09-01", "2020-09-08", "2020-09-15"]),
                         "home_team_id": ["A", "B", "A"], "away_team_id": ["B", "A", "B"],
                         "home_goals": [1, 0, 2], "away_goals": [0, 0, 1]})
    before = elo_features(rows)
    changed = rows.copy()
    changed.loc[2, ["home_goals", "away_goals"]] = [0, 9]
    pd.testing.assert_frame_equal(before, elo_features(changed))


def test_ordinal_and_market_residual_probability_contract():
    rng = np.random.default_rng(7)
    x = rng.normal(size=(90, 3))
    y = np.tile([0, 1, 2], 30)
    market = np.tile([0.45, 0.25, 0.30], (90, 1))
    for p in [OrdinalLogit().fit(x, y).predict_proba(x),
              MarketResidual().fit(x, y, market).predict_proba(x, market)]:
        assert (p > 0).all()
        np.testing.assert_allclose(p.sum(axis=1), 1)


def test_selection_refuses_holdout_and_closing_odds_are_not_residual_inputs():
    from experiments.run_phase_b import HOLDOUT, market_probabilities, validate
    with pytest.raises(ValueError, match="Holdout"):
        validate(pd.DataFrame({"season": [HOLDOUT]}))
    raw = pd.DataFrame({"B365H": [2.0], "B365D": [3.0], "B365A": [4.0],
                        "B365CH": [1.5], "B365CD": [4.0], "B365CA": [6.0]})
    original = market_probabilities(raw)
    changed = raw.assign(B365CH=20.0, B365CD=1.1, B365CA=20.0)
    pd.testing.assert_frame_equal(original, market_probabilities(changed))


@pytest.mark.parametrize("dc,use_xg", [(False, False), (True, False), (False, True)])
def test_week_forecasts_ignore_target_week_results(dc, use_xg):
    path = DATA_DIR / "phase_b/history.csv"
    if not path.exists():
        pytest.skip("Run historical_backfill to enable local real-source integration tests")
    matches = pd.read_csv(path, parse_dates=["date"])
    ids = matches.loc[matches.date.between("2024-01-01", "2024-01-07"), "match_id"]
    assert len(ids)
    original = strength_forecasts(matches, ids, 0.004, use_xg=use_xg, dc=dc)
    changed = matches.copy()
    future = changed.date >= pd.Timestamp("2024-01-01")
    changed.loc[future, ["home_goals", "away_goals", "home_xg", "away_xg"]] = [9, 0, 8., 0.1]
    again = strength_forecasts(changed, ids, 0.004, use_xg=use_xg, dc=dc)
    pd.testing.assert_frame_equal(original, again)
