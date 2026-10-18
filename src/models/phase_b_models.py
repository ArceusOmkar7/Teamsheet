"""Small chronological models for the Phase B comparison.

Inputs: validated results/xG history; features use strictly earlier calendar dates.
Outputs: weekly Poisson/Dixon-Coles probabilities, Elo features, ordinal/residual models.
Decisions: ridge team strengths; joint low-score Dixon-Coles correction; no synthetic
observations. Unseen teams receive zero-centered MODEL priors, never claimed as data.
Run: imported by python -m experiments.run_phase_b
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logsumexp
from scipy.stats import poisson, skellam
from sklearn.preprocessing import StandardScaler

PROB_COLS = ["p_home", "p_draw", "p_away"]


def dc_tau(hg, ag, lh, la, rho):
    """Dixon-Coles low-score multiplier; rho=0 recovers independent Poisson."""
    return np.select([(hg == 0) & (ag == 0), (hg == 0) & (ag == 1),
                      (hg == 1) & (ag == 0), (hg == 1) & (ag == 1)],
                     [1 - lh * la * rho, 1 + lh * rho, 1 + la * rho, 1 - rho], default=1.0)


def outcome_probs(lh, la, rho=0.0):
    """Exact Poisson tails plus the four-cell DC correction (no score truncation)."""
    tau = dc_tau(np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1]), lh, la, rho)
    if not np.isfinite(tau).all() or (tau <= 0).any():
        raise ValueError("Non-positive Dixon-Coles probability correction")
    shift = rho * lh * la * np.exp(-lh - la)
    p = np.array([skellam.sf(0, lh, la) + shift,
                  skellam.pmf(0, lh, la) - 2 * shift,
                  skellam.cdf(-1, lh, la) + shift])
    if not np.isfinite(p).all() or (p < 0).any() or not np.isclose(p.sum(), 1):
        raise ValueError("Invalid outcome probabilities")
    return p


def _objective(theta, h, a, gh, ga, weights, n, dc, l2=0.1):
    att, dfn = theta[:n], theta[n:2 * n]
    base, home = theta[2 * n:2 * n + 2]
    lh, la = np.exp(base + home + att[h] - dfn[a]), np.exp(base + att[a] - dfn[h])
    rh, ra = gh - lh, ga - la
    ll = gh * np.log(lh) - lh + ga * np.log(la) - la
    g_rho = []
    if dc:
        rho = theta[-1]
        tau = dc_tau(gh, ga, lh, la, rho)
        # A finite, differentiable barrier lets line search recover from invalid
        # trial steps. Returning inf + zero gradient can falsely signal convergence.
        eps = 1e-4
        safe_tau = np.maximum(tau, eps)
        delta = (tau - eps) / eps
        log_tau = np.where(tau >= eps, np.log(safe_tau), np.log(eps) + delta - 0.5 * delta ** 2)
        slope = np.where(tau >= eps, 1 / safe_tau, (1 - delta) / eps)
        m00, m01 = (gh == 0) & (ga == 0), (gh == 0) & (ga == 1)
        m10, m11 = (gh == 1) & (ga == 0), (gh == 1) & (ga == 1)
        dh = np.select([m00, m01], [-lh * la * rho, lh * rho], default=0.0)
        da = np.select([m00, m10], [-lh * la * rho, la * rho], default=0.0)
        dr = np.select([m00, m01, m10, m11], [-lh * la, lh, la, -np.ones_like(lh)], default=0.0)
        rh, ra = rh + dh * slope, ra + da * slope
        ll = ll + log_tau
        g_rho = [-np.sum(weights * dr * slope)]
    rh, ra = weights * rh, weights * ra
    g_att = -(np.bincount(h, rh, minlength=n) + np.bincount(a, ra, minlength=n)) + 2 * l2 * att
    g_def = np.bincount(a, rh, minlength=n) + np.bincount(h, ra, minlength=n) + 2 * l2 * dfn
    grad = np.r_[g_att, g_def, -(rh + ra).sum(), -rh.sum(), g_rho]
    return -np.sum(weights * ll) + l2 * (att @ att + dfn @ dfn), grad


def fit_strengths(train, ref_date, xi, use_xg=False, dc=False):
    """Fit on strictly past observations. Non-convergence raises instead of persisting a model."""
    if train.empty or not (train.date < ref_date).all():
        raise ValueError("Strength training must be nonempty and strictly before forecast date")
    goals = ["home_xg", "away_xg"] if use_xg else ["home_goals", "away_goals"]
    train = train.dropna(subset=goals)
    if len(train) < 100:
        raise ValueError("Insufficient observed history for strengths")
    if use_xg and dc:
        raise ValueError("Low-score DC likelihood requires integer goals, not fractional xG")
    teams = sorted(set(train.home_team_id) | set(train.away_team_id))
    idx = {team: i for i, team in enumerate(teams)}
    h, a = train.home_team_id.map(idx).to_numpy(), train.away_team_id.map(idx).to_numpy()
    gh, ga = train[goals].to_numpy(dtype=float).T
    weights = np.exp(-xi * (ref_date - train.date).dt.days.to_numpy())
    n = len(teams)
    initial = np.r_[np.zeros(2 * n), np.log((gh.mean() + ga.mean()) / 2), 0.2]
    bounds = [(-2, 2)] * (2 * n) + [(-1, 1.5), (-0.5, 1)]
    if dc:
        initial = np.r_[initial, 0.0]
        bounds += [(-0.2, 0.2)]
    result = minimize(_objective, initial, args=(h, a, gh, ga, weights, n, dc), jac=True,
                      method="L-BFGS-B", bounds=bounds,
                      options={"maxiter": 1000, "maxls": 100, "ftol": 1e-12, "gtol": 1e-6})
    if not result.success or not np.isfinite(result.fun):
        raise RuntimeError(f"Strength fit failed at {ref_date}: {result.message}")
    projected = result.jac.copy()
    for i, (lower, upper) in enumerate(bounds):
        if (result.x[i] <= lower + 1e-7 and projected[i] > 0) or (result.x[i] >= upper - 1e-7 and projected[i] < 0):
            projected[i] = 0
    if np.abs(projected).max() > max(.001, 1e-4 * weights.sum()):
        raise RuntimeError(f"False strength convergence at {ref_date}: projected gradient {np.abs(projected).max()}")
    return idx, result.x


def strength_forecasts(matches, target_ids, xi, use_xg=False, dc=False):
    """Refit once per calendar week; no target-week results can enter that week's fit."""
    df = matches.sort_values(["date", "match_id"])
    targets = df[df.match_id.isin(target_ids)]
    out = []
    for _, week in targets.groupby(targets.date.dt.to_period("W")):
        ref = week.date.min()
        train = df[(df.date < ref) & (df.date >= ref - pd.Timedelta(days=3 * 365))]
        idx, theta = fit_strengths(train, ref, xi, use_xg, dc)
        n = len(idx)
        att, dfn, base, home = theta[:n], theta[n:2 * n], theta[2 * n], theta[2 * n + 1]
        rho = theta[-1] if dc else 0.0
        for m in week.itertuples():
            ah, dh = (att[idx[m.home_team_id]], dfn[idx[m.home_team_id]]) if m.home_team_id in idx else (0.0, 0.0)
            aa, da = (att[idx[m.away_team_id]], dfn[idx[m.away_team_id]]) if m.away_team_id in idx else (0.0, 0.0)
            lh, la = np.exp(base + home + ah - da), np.exp(base + aa - dh)
            p = outcome_probs(lh, la, rho)
            out.append({"match_id": m.match_id, "p_home": p[0], "p_draw": p[1], "p_away": p[2],
                        "log_home_rate": np.log(lh), "log_away_rate": np.log(la),
                        "home_attack": ah, "away_attack": aa, "home_defence": dh, "away_defence": da,
                        "home_advantage": home, "rho": rho, "fit_as_of": ref,
                        "last_training_date": train.date.max()})
    return pd.DataFrame(out).set_index("match_id")


def elo_features(matches, k=20, home_advantage=65):
    """Elo with day-batched updates and season shrinkage; values are model ratings."""
    df = matches.sort_values(["date", "match_id"])
    ratings, records = {}, []
    previous_clubs, active_clubs, season = set(), set(), None
    for _, day in df.groupby("date"):
        for m in day.itertuples():
            if m.season != season:
                previous_clubs, active_clubs = active_clubs, set()
                ratings = {t: 0.85 * r + 0.15 * 1500 for t, r in ratings.items()}
                season = m.season
            for team in [m.home_team_id, m.away_team_id]:
                if team not in active_clubs:
                    if previous_clubs and team not in previous_clubs:
                        ratings[team] = 1420.0
                    ratings.setdefault(team, 1500.0)
                    active_clubs.add(team)
            records.append({"match_id": m.match_id, "elo_diff": ratings[m.home_team_id] - ratings[m.away_team_id]})
        changes = {}
        for m in day.itertuples():
            h, a = m.home_team_id, m.away_team_id
            expected = expit((ratings[h] + home_advantage - ratings[a]) * np.log(10) / 400)
            actual = float(m.home_goals > m.away_goals) + 0.5 * float(m.home_goals == m.away_goals)
            margin = abs(m.home_goals - m.away_goals)
            multiplier = 1.5 if margin == 2 else 1.75 + (margin - 3) / 8 if margin >= 3 else 1.0
            delta = k * multiplier * (actual - expected)
            changes[h] = changes.get(h, 0) + delta
            changes[a] = changes.get(a, 0) - delta
        for team, delta in changes.items():
            ratings[team] += delta
    return pd.DataFrame(records).set_index("match_id")


class OrdinalLogit:
    """Proportional-odds H/D/A model with ordered thresholds and ridge coefficients."""

    def __init__(self, penalty=1.0):
        self.penalty = penalty

    @staticmethod
    def _probs(theta, x):
        z = x @ theta[:-2]
        lo = theta[-2]
        hi = lo + np.logaddexp(0, theta[-1]) + 1e-6
        c0, c1 = expit(lo - z), expit(hi - z)
        return np.column_stack([c0, c1 - c0, 1 - c1])

    def fit(self, x, y):
        self.scaler = StandardScaler().fit(x)
        x = self.scaler.transform(x)
        y = np.asarray(y, dtype=int)

        def objective(theta):
            p = self._probs(theta, x)
            return -np.log(np.maximum(p[np.arange(len(y)), y], 1e-15)).sum() + self.penalty * (theta[:-2] @ theta[:-2])

        result = minimize(objective, np.r_[np.zeros(x.shape[1]), -0.5, 0.0], method="L-BFGS-B",
                          options={"maxiter": 1000, "ftol": 1e-10})
        if not result.success:
            raise RuntimeError(f"Ordinal fit failed: {result.message}")
        self.theta = result.x
        return self

    def predict_proba(self, x):
        return self._probs(self.theta, self.scaler.transform(x))


class MarketResidual:
    """Regularized multinomial correction with fixed pre-closing market-logit offset."""

    def __init__(self, penalty=100.0):
        self.penalty = penalty

    def fit(self, x, y, market):
        self.scaler = StandardScaler().fit(x)
        x = np.column_stack([np.ones(len(x)), self.scaler.transform(x)])
        y = np.asarray(y, dtype=int)
        offsets = np.log(market)
        target = np.eye(3)[y]

        def objective(flat):
            beta = flat.reshape(x.shape[1], 3)
            logits = offsets + x @ beta
            logp = logits - logsumexp(logits, axis=1, keepdims=True)
            value = -np.sum(target * logp) + self.penalty * np.sum(beta ** 2)
            grad = x.T @ (np.exp(logp) - target) + 2 * self.penalty * beta
            return value, grad.ravel()

        result = minimize(objective, np.zeros(x.shape[1] * 3), jac=True, method="L-BFGS-B",
                          options={"maxiter": 500, "ftol": 1e-10})
        if not result.success:
            raise RuntimeError(f"Market residual fit failed: {result.message}")
        self.beta = result.x.reshape(x.shape[1], 3)
        return self

    def predict_proba(self, x, market):
        x = np.column_stack([np.ones(len(x)), self.scaler.transform(x)])
        logits = np.log(market) + x @ self.beta
        return np.exp(logits - logsumexp(logits, axis=1, keepdims=True))
