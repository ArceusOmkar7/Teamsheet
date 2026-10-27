"""
src/models/market_stack.py
==========================
Log-linear pooling of market probabilities with one or more model forecasts.

Inputs:  (n, 3) market probabilities, optional (n, 3) model probabilities, outcomes 0/1/2 (H/D/A).
Outputs: pooled (n, 3) probabilities and the fitted weights.

Design decisions:
  - logit_k = a * log p_market_k + sum_j b_j * log p_model_j_k + c_k, with c_draw = 0, softmax over
    k. a = 1, b = 0, c = 0 returns the market unchanged, so each b_j measures what model j adds.
  - Unpenalised maximum likelihood (BFGS on an analytic gradient): 3 + J parameters on hundreds
    of matches per fold; no shrinkage choice to tune.
  - Probabilities must be strictly positive; zeros raise instead of being clipped.
  - Anchored mode (use_market_weight=False, use_intercepts=False) fits only the model weights,
    so b = 0 reproduces the raw market exactly; b2-02 found free market terms fit on earlier
    seasons cost log loss (+0.0013), so added value is measured in this mode.

Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
from scipy.optimize import minimize
from scipy.special import log_softmax


class LogLinearPool:
    def __init__(self, use_market_weight: bool = True, use_intercepts: bool = True):
        self.use_market_weight = use_market_weight
        self.use_intercepts = use_intercepts

    @staticmethod
    def _logs(market, models):
        stacked = [np.asarray(market, dtype=float)] + [np.asarray(m, dtype=float) for m in models]
        if any((p <= 0).any() or not np.isfinite(p).all() for p in stacked):
            raise ValueError("Pooling needs strictly positive, finite probabilities")
        return np.stack([np.log(p) for p in stacked])  # (1 + J, n, 3)

    def _unpack(self, theta, n_models):
        a = theta[0] if self.use_market_weight else 1.0
        i = 1 if self.use_market_weight else 0
        b = theta[i:i + n_models]
        c = theta[i + n_models:] if self.use_intercepts else np.zeros(2)
        return a, b, np.array([c[0], 0.0, c[1]])

    def _logits(self, theta, logs):
        a, b, c = self._unpack(theta, len(logs) - 1)
        return a * logs[0] + np.tensordot(b, logs[1:], axes=1) + c

    def fit(self, market, models, y):
        logs, y = self._logs(market, models), np.asarray(y)
        onehot = np.eye(3)[y]
        n_models = len(logs) - 1

        def nll(theta):
            logp = log_softmax(self._logits(theta, logs), axis=1)
            resid = np.exp(logp) - onehot  # d nll / d logit, per match
            grad = [(resid * logs[0]).sum()] if self.use_market_weight else []
            grad += [(resid * logs[1 + j]).sum() for j in range(n_models)]
            if self.use_intercepts:
                grad += [resid[:, 0].sum(), resid[:, 2].sum()]
            return -logp[np.arange(len(y)), y].sum(), np.array(grad)

        start = np.r_[[1.0] if self.use_market_weight else [], np.zeros(n_models),
                      [0.0, 0.0] if self.use_intercepts else []]
        result = minimize(nll, start, jac=True, method="BFGS", options={"gtol": 1e-8, "maxiter": 1000})
        if not result.success and np.abs(result.jac).max() > 1e-4:
            raise ValueError(f"Log-linear pool did not converge: {result.message}")
        self.theta_ = result.x
        a, b, c = self._unpack(result.x, n_models)
        self.weights_ = {"market": float(a), "models": [float(v) for v in b], "intercepts": [float(c[0]), float(c[2])]}
        return self

    def predict_proba(self, market, models):
        return np.exp(log_softmax(self._logits(self.theta_, self._logs(market, models)), axis=1))
