"""Asian-handicap / over-under market model tests; toy odds here are tests, never data."""

import numpy as np
import pytest
from scipy.stats import poisson

from src.models import ah_market as ah
from src.models.phase_b_models import outcome_probs


def _point_mass(gd):
    pmf = np.zeros(len(ah.GD))
    pmf[ah.GD == gd] = 1.0
    return pmf


def test_quarter_line_payouts_match_hegarty_whelan_examples():
    one_goal_win = _point_mass(1)
    assert ah.ah_expected_payouts(one_goal_win, -1.0, 1.9, 2.0) == (1.0, 1.0)  # integer line: refund
    home, away = ah.ah_expected_payouts(one_goal_win, -1.25, 1.9, 2.0)
    assert (home, away) == pytest.approx((0.5, 1.5))  # strong side half refund; weak side half win
    home, away = ah.ah_expected_payouts(one_goal_win, -0.75, 1.9, 2.0)
    assert (home, away) == pytest.approx((1.45, 0.5))  # strong side half win; weak side half refund


def _fair_odds(lh, la, rho, line, margin=0.95):
    pmf = ah.goal_difference_pmf(lh, la, rho)
    halves = ah.half_lines(line)
    win = np.mean([pmf[ah.GD > -h].sum() for h in halves])
    push = np.mean([pmf[ah.GD == -h].sum() for h in halves])
    lose = 1 - win - push
    p_over = 1 - poisson.cdf(2, lh + la)
    return ((1 - push) / win * margin, (1 - push) / lose * margin, margin / p_over, margin / (1 - p_over))


@pytest.mark.parametrize("line", [-1.5, -1.25, -1.0, -0.75, -0.25, 0.0, 0.5])
@pytest.mark.parametrize("rho", [0.0, -0.1])
def test_solver_recovers_rates_from_odds_with_a_margin(line, rho):
    lh, la = 1.7, 1.05
    odds = _fair_odds(lh, la, rho, line)
    assert ah.solve_rates(line, *odds, rho=rho) == pytest.approx((lh, la), rel=1e-6)
    assert ah.implied_1x2(line, *odds, rho=rho) == pytest.approx(outcome_probs(lh, la, rho), abs=1e-8)


def test_negative_rho_raises_the_draw_and_leaves_over_under_unchanged():
    base, dc = ah.goal_difference_pmf(1.4, 1.1), ah.goal_difference_pmf(1.4, 1.1, -0.1)
    assert dc[ah.GD == 0] > base[ah.GD == 0] and np.isclose(dc.sum(), base.sum())


def test_infeasible_dixon_coles_correction_raises():
    with pytest.raises(ValueError, match="Dixon-Coles"):
        ah.goal_difference_pmf(4.5, 0.3, -0.25)
