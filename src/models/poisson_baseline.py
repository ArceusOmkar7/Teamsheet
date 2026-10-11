"""
src/models/poisson_baseline.py
===============================
Time-decayed Poisson team-strength baseline (Dixon-Coles style weighting, without the low-score rho term).

Inputs:  matches with date, home_team_id, away_team_id, home_goals, away_goals.
Outputs: walk_forward_probs -> [P(H), P(D), P(A)] for each target match, from a model refit once per
         calendar week on matches strictly before that week.

Design decisions:
  - log(lambda_home) = home_adv + attack[h] - defence[a]; log(lambda_away) = attack[a] - defence[h].
  - Each past match is weighted by exp(-xi * days_ago); xi is chosen on a validation season, never the holdout.
  - Small L2 penalty keeps teams with little history (promoted clubs) near league average.
  - Outcome probabilities from the independent-Poisson score grid up to MAX_GOALS.

Run: imported by src/models/benchmark.py
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

MAX_GOALS = 10
L2 = 0.01
HISTORY_DAYS = 3 * 365


def _fit(train: pd.DataFrame, ref_date: pd.Timestamp, xi: float):
    teams = sorted(set(train["home_team_id"]) | set(train["away_team_id"]))
    idx = {t: i for i, t in enumerate(teams)}
    h = train["home_team_id"].map(idx).values
    a = train["away_team_id"].map(idx).values
    hg = train["home_goals"].values.astype(float)
    ag = train["away_goals"].values.astype(float)
    w = np.exp(-xi * (ref_date - train["_date"]).dt.days.values)
    n = len(teams)

    def nll(theta):
        att, dfn, home = theta[:n], theta[n:2 * n], theta[-1]
        lh = home + att[h] - dfn[a]
        la = att[a] - dfn[h]
        ll = w * (hg * lh - np.exp(lh) + ag * la - np.exp(la))
        return -ll.sum() + L2 * (att @ att + dfn @ dfn)

    def grad(theta):
        att, dfn, home = theta[:n], theta[n:2 * n], theta[-1]
        lh = home + att[h] - dfn[a]
        la = att[a] - dfn[h]
        rh = w * (hg - np.exp(lh))
        ra = w * (ag - np.exp(la))
        g_att = -(np.bincount(h, rh, n) + np.bincount(a, ra, n)) + 2 * L2 * att
        g_dfn = (np.bincount(a, rh, n) + np.bincount(h, ra, n)) + 2 * L2 * dfn
        return np.concatenate([g_att, g_dfn, [-rh.sum()]])

    res = minimize(nll, np.zeros(2 * n + 1), jac=grad, method="L-BFGS-B")
    return idx, res.x[:n], res.x[n:2 * n], res.x[-1]


def _outcome_probs(lh: float, la: float) -> np.ndarray:
    goals = np.arange(MAX_GOALS + 1)
    grid = np.outer(poisson.pmf(goals, lh), poisson.pmf(goals, la))
    p = np.array([np.tril(grid, -1).sum(), np.trace(grid), np.triu(grid, 1).sum()])
    return p / p.sum()


def walk_forward_probs(matches: pd.DataFrame, target_ids: pd.Index, xi: float) -> pd.DataFrame:
    """Probabilities for matches in target_ids; each week is predicted by a fit on strictly earlier matches."""
    df = matches.assign(_date=pd.to_datetime(matches["date"])).sort_values("_date")
    targets = df[df["match_id"].isin(target_ids)]
    out = []
    for _, week in targets.groupby(targets["_date"].dt.to_period("W")):
        ref = week["_date"].min()
        train = df[(df["_date"] < ref) & (df["_date"] >= ref - pd.Timedelta(days=HISTORY_DAYS))]
        idx, att, dfn, home = _fit(train, ref, xi)
        for m in week.itertuples():
            ah, dh = (att[idx[m.home_team_id]], dfn[idx[m.home_team_id]]) if m.home_team_id in idx else (0.0, 0.0)
            aa, da = (att[idx[m.away_team_id]], dfn[idx[m.away_team_id]]) if m.away_team_id in idx else (0.0, 0.0)
            p = _outcome_probs(np.exp(home + ah - da), np.exp(aa - dh))
            out.append({"match_id": m.match_id, "p_home": p[0], "p_draw": p[1], "p_away": p[2]})
    return pd.DataFrame(out).set_index("match_id")
