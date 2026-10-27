"""
src/models/ah_market.py
=======================
1X2 probabilities implied jointly by Asian-handicap (AH) and over/under 2.5 goals odds.

Inputs:  home AH line (handicap added to the home side's goals, e.g. -0.75), decimal AH odds
         for the home and away side, decimal over/under 2.5 odds, and a Dixon-Coles rho.
Outputs: home/away expected goals that make both markets efficient, and the implied
         home/draw/away probabilities (exact Skellam tails plus the DC low-score shift).

Design decisions:
  - Market efficiency follows Hegarty & Whelan (2023, UCD WP23/05): every bet in a market has
    the same expected payout. Their mapping fixes the refund probability at its historical
    average and returns handicap-outcome probabilities only; here a two-parameter score model
    supplies refund and draw probabilities instead, so this is an adaptation, not their method.
  - Quarter lines are split into the two neighbouring half-stakes; a push refunds the stake.
  - Two equations (AH sides equal payout, O/U sides equal payout) in two unknowns
    (log home rate, log away rate), solved by bounded least squares with a residual check. The DC shift only moves mass
    among 0-0, 1-0, 0-1, 1-1, so it never changes over/under 2.5.
  - No solution, or a non-positive DC correction, raises; nothing is clipped or imputed.

Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.stats import poisson

from src.models.phase_b_models import dc_tau, outcome_probs

GD = np.arange(-20, 21)  # goal-difference support; mass beyond 20 goals is negligible for EPL rates
RESIDUAL_TOLERANCE = 1e-9


def half_lines(line: float) -> list:
    """A quarter line splits the stake across the two neighbouring half/integer lines."""
    return [line - 0.25, line + 0.25] if round(line * 4) % 2 else [line]


def goal_difference_pmf(lh: float, la: float, rho: float = 0.0) -> np.ndarray:
    """Goal-difference distribution from the exact Poisson score grid with the DC correction.
    Built from Poisson pmfs, not scipy's skellam, whose pmf is too noisy for finite differences."""
    tau = dc_tau(np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1]), lh, la, rho)
    if not np.isfinite(tau).all() or (tau <= 0).any():
        raise ValueError("Non-positive Dixon-Coles probability correction")
    goals = np.arange(GD[-1] + 1)
    grid = np.outer(poisson.pmf(goals, lh), poisson.pmf(goals, la))
    grid[:2, :2] *= tau.reshape(2, 2)
    diff = goals[:, None] - goals[None, :]
    return np.bincount((diff + GD[-1]).ravel(), weights=grid.ravel(), minlength=len(GD))


def ah_expected_payouts(pmf: np.ndarray, line: float, odds_home: float, odds_away: float):
    """Expected payout per unit stake on each AH side; the away side's handicap is -line."""
    home, away = 0.0, 0.0
    halves = half_lines(line)
    for half in halves:
        win_home, push = pmf[GD > -half].sum(), pmf[GD == -half].sum()
        home += odds_home * win_home + push
        away += odds_away * (1.0 - win_home - push) + push
    return home / len(halves), away / len(halves)


def solve_rates(line, odds_home, odds_away, odds_over, odds_under, rho=0.0):
    """Home/away expected goals making the AH and O/U markets efficient."""
    def residuals(x):
        lh, la = np.exp(x)
        e_home, e_away = ah_expected_payouts(goal_difference_pmf(lh, la, rho), line, odds_home, odds_away)
        p_under = poisson.cdf(2, lh + la)
        return [e_home - e_away, (1 - p_under) * odds_over - p_under * odds_under]

    fair_under = odds_over / (odds_over + odds_under)
    total = brentq(lambda t: poisson.cdf(2, t) - fair_under, 0.05, 15.0)
    # For rho < 0 the DC multipliers 1 + rate * rho stay positive only below -1/rho; keep the
    # solver inside that region (rho in [0, 1) needs rate products below 1/rho, far above EPL rates).
    upper = np.log(-1 / rho) - 1e-6 if rho < 0 else np.log(15.0)
    start = np.clip(np.log(np.maximum([(total - line) / 2, (total + line) / 2], 0.1)), np.log(0.02), upper - 1e-3)
    sol = least_squares(residuals, start, bounds=(np.log(0.01), upper), xtol=1e-15, ftol=1e-15, gtol=1e-15)
    if np.max(np.abs(residuals(sol.x))) > RESIDUAL_TOLERANCE:
        if rho < 0 and sol.x.max() >= upper - 1e-4:
            raise ValueError(f"Dixon-Coles rho={rho} infeasible for this market (rate at the -1/rho bound)")
        raise ValueError(f"AH/OU market has no consistent rates: line={line}, odds="
                         f"{odds_home},{odds_away},{odds_over},{odds_under}, rho={rho}")
    return tuple(np.exp(sol.x))


def implied_1x2(line, odds_home, odds_away, odds_over, odds_under, rho=0.0) -> np.ndarray:
    lh, la = solve_rates(line, odds_home, odds_away, odds_over, odds_under, rho)
    return outcome_probs(lh, la, rho)
