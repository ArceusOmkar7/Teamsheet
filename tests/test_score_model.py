import json
import math

import numpy as np
import pandas as pd
import pytest

from src.models import score_model
from src.models.score_model import (OddsEloBook, ScoreModel, covariate_frame, score_grid, score_matrix_1x2,
                                    sot_elo_diffs)

HISTORY = score_model.HISTORY_PATH
pytestmark = pytest.mark.skipif(not HISTORY.exists(), reason="data/phase_b/history.csv not built")


@pytest.fixture(scope="module")
def history():
    return pd.read_csv(HISTORY, parse_dates=["date"])


@pytest.mark.parametrize("forecaster, covariates", [
    ("odds_elo_poisson_sot_elo", ["odds_elo_diff", "sot_elo_diff"]),  # production (b2-16)
    ("odds_elo_poisson_diag", ["odds_elo_diff"]),  # previous production (b2-09), a benchmark row
])
def test_production_fit_reproduces_the_preregistered_forecaster(history, forecaster, covariates):
    # The persisted model must be the evaluated one: fitted through 2024/25 it gives exactly the
    # pre-registered forecaster's 2025/26 forecasts.
    from experiments.b2_candidates import FORECASTERS
    expected = FORECASTERS[forecaster](history, "2025-2026")
    model = ScoreModel.fit(history[history.season <= "2024-2025"], "2024-2025", covariates)
    x = covariate_frame(history).loc[expected.index, covariates]
    assert np.allclose(model.predict_proba(x), expected.to_numpy(), atol=1e-10)
    restored = ScoreModel(json.loads(json.dumps(model.params)))
    assert np.array_equal(restored.predict_proba(x), model.predict_proba(x))


def test_current_season_shots_take_precedence_and_missing_shots_do_not_move_ratings(history):
    played = history[history.season == "2024-2025"].sort_values("date")
    base = sot_elo_diffs(played)
    first = played.match_id.iloc[0]
    later = played.match_id[played.date > played.date.iloc[0]]
    own = played.assign(home_sot=np.nan, away_sot=np.nan)
    own.loc[own.match_id == first, ["home_sot", "away_sot"]] = [np.nan, 3.0]  # incomplete: no update
    without_first = sot_elo_diffs(own)
    assert not np.allclose(without_first.loc[later], base.loc[later])
    own.loc[own.match_id == first, ["home_sot", "away_sot"]] = [9.0, 0.0]  # own column, unlike the E0 file
    assert not np.allclose(sot_elo_diffs(own).loc[later], base.loc[later])
    own.loc[own.match_id == first, ["home_sot", "away_sot"]] = score_model.e0_shots_on_target().loc[first].to_numpy()
    assert np.array_equal(sot_elo_diffs(own).loc[later], base.loc[later])


def test_grid_outputs_are_consistent_with_1x2():
    home, away = np.array([1.7, 0.8]), np.array([1.0, 1.6])
    grid = score_grid(home, away, 0.08)
    assert np.allclose(grid.sum(axis=(1, 2)), 1)
    goals = np.arange(grid.shape[1])
    one_x_two = np.column_stack([np.tril(grid, -1).sum(axis=(1, 2)), np.trace(grid, axis1=1, axis2=2),
                                 np.triu(grid, 1).sum(axis=(1, 2))])
    assert np.allclose(one_x_two, score_matrix_1x2(home, away, 0.08))
    model = ScoreModel({"inflation": 0.0, "sides": {s: {"mean": [0.0], "scale": [1.0], "coef": [0.0], "intercept": np.log(r)}
                                                    for s, r in [("home_goals", 1.5), ("away_goals", 1.0)]}})
    out = model.predict([[0.0]])
    # Without inflation the expected margin is the rate difference, less the mass above 10 goals (~5e-6).
    assert out["expected_goal_diff"][0] == pytest.approx(0.5, abs=1e-5)
    assert out["p_over_2_5"][0] == pytest.approx(1 - sum(np.exp(-2.5) * 2.5 ** k / math.factorial(k) for k in range(3)), abs=1e-6)


def test_upcoming_fixtures_use_ratings_after_the_last_played_match(history):
    played = history[history.season == "2024-2025"]
    book = OddsEloBook(history[history.season <= "2024-2025"])
    last = played.sort_values("date").iloc[-1]
    diff = book.fixture_diffs([(last.home_team_id, last.away_team_id)])[0]
    # The last match's own odds and shots moved the ratings, so the rematch differs from its pre-match values.
    assert diff[0] != pytest.approx(book.match_diff(last.match_id))
    assert diff[1] != pytest.approx(book.played_covariates.sot_elo_diff.loc[last.match_id])
    again = OddsEloBook(history[history.season <= "2024-2025"]).fixture_diffs([(last.home_team_id, last.away_team_id)])[0]
    assert np.array_equal(diff, again)
