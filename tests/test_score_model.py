import math

import numpy as np
import pandas as pd
import pytest

from src.models import score_model
from src.models.score_model import OddsEloBook, ScoreModel, odds_elo_diffs, score_grid, score_matrix_1x2

HISTORY = score_model.HISTORY_PATH
pytestmark = pytest.mark.skipif(not HISTORY.exists(), reason="data/phase_b/history.csv not built")


@pytest.fixture(scope="module")
def history():
    return pd.read_csv(HISTORY, parse_dates=["date"])


def test_production_fit_reproduces_the_preregistered_forecaster(history):
    # The persisted model must be the evaluated one: fitted through 2024/25 it gives exactly the
    # b2-08/b2-09 odds_elo_poisson_diag forecasts for 2025/26.
    from experiments.b2_candidates import FORECASTERS
    expected = FORECASTERS["odds_elo_poisson_diag"](history, "2025-2026")
    model = ScoreModel.fit(history[history.season <= "2024-2025"], "2024-2025")
    diffs = odds_elo_diffs(history).loc[expected.index]
    assert np.allclose(model.predict_proba(diffs), expected.to_numpy(), atol=1e-10)
    restored = ScoreModel({**model.params})
    assert np.array_equal(restored.predict_proba(diffs), model.predict_proba(diffs))


def test_grid_outputs_are_consistent_with_1x2():
    home, away = np.array([1.7, 0.8]), np.array([1.0, 1.6])
    grid = score_grid(home, away, 0.08)
    assert np.allclose(grid.sum(axis=(1, 2)), 1)
    goals = np.arange(grid.shape[1])
    one_x_two = np.column_stack([np.tril(grid, -1).sum(axis=(1, 2)), np.trace(grid, axis1=1, axis2=2),
                                 np.triu(grid, 1).sum(axis=(1, 2))])
    assert np.allclose(one_x_two, score_matrix_1x2(home, away, 0.08))
    model = ScoreModel({"inflation": 0.0, "sides": {s: {"mean": 0.0, "scale": 1.0, "coef": 0.0, "intercept": np.log(r)}
                                                    for s, r in [("home_goals", 1.5), ("away_goals", 1.0)]}})
    out = model.predict([0.0])
    # Without inflation the expected margin is the rate difference, less the mass above 10 goals (~5e-6).
    assert out["expected_goal_diff"][0] == pytest.approx(0.5, abs=1e-5)
    assert out["p_over_2_5"][0] == pytest.approx(1 - sum(np.exp(-2.5) * 2.5 ** k / math.factorial(k) for k in range(3)), abs=1e-6)


def test_upcoming_fixtures_use_ratings_after_the_last_played_match(history):
    played = history[history.season == "2024-2025"]
    book = OddsEloBook(history[history.season <= "2024-2025"])
    last = played.sort_values("date").iloc[-1]
    diff = book.fixture_diffs([(last.home_team_id, last.away_team_id)])[0]
    # The last match's own odds moved the ratings, so the rematch differs from its pre-match value.
    assert diff != pytest.approx(book.match_diff(last.match_id))
    again = OddsEloBook(history[history.season <= "2024-2025"]).fixture_diffs([(last.home_team_id, last.away_team_id)])[0]
    assert diff == again
