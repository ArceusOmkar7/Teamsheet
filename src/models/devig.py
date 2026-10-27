"""
src/models/devig.py
===================
Converts bookmaker decimal odds into fair outcome probabilities (removes the margin).

Inputs:  (n, k) array of decimal odds, e.g. home/draw/away.
Outputs: (n, k) array of probabilities summing to 1; rows with missing or invalid odds
         (NaN, <= 1) come back as NaN rows so callers report coverage instead of imputing.

Design decisions:
  - proportional: divide implied probabilities by their sum (the method used so far; it
    over-prices longshots, Buchdahl 'Wisdom of the Crowd').
  - power (Buchdahl's 'logarithmic'): p_i = q_i ** k with k chosen so the row sums to 1.
  - shin: Shin's insider-trading model, p_i = (sqrt(z^2 + 4(1-z) q_i^2 / S) - z) / (2(1-z)),
    with z solved so the row sums to 1. Needs a positive margin (S > 1).
  - Roots are found per row with brentq on a bracket that contains the solution by
    construction; a row without a valid bracket raises instead of being guessed.

Run: imported by src/models/benchmark.py-style evaluations and experiments/b2_harness.py.
"""

import numpy as np
from scipy.optimize import brentq

METHODS = ("proportional", "power", "shin")


def _power_row(q: np.ndarray) -> np.ndarray:
    k = brentq(lambda k: (q ** k).sum() - 1.0, 1e-3, 50.0)
    return q ** k


def _shin_row(q: np.ndarray) -> np.ndarray:
    s = q.sum()
    if s <= 1.0:
        raise ValueError(f"Shin de-vig needs a positive margin; implied sum {s:.4f}")

    def probs(z):
        return (np.sqrt(z * z + 4 * (1 - z) * q * q / s) - z) / (2 * (1 - z))

    z = brentq(lambda z: probs(z).sum() - 1.0, 0.0, 0.999)
    return probs(z)


def devig(odds, method: str = "shin") -> np.ndarray:
    """Fair probabilities from decimal odds by the named method (see module docstring)."""
    if method not in METHODS:
        raise ValueError(f"Unknown de-vig method {method!r}; expected one of {METHODS}")
    odds = np.asarray(odds, dtype=float)
    out = np.full(odds.shape, np.nan)
    valid = np.isfinite(odds).all(axis=1) & (odds > 1).all(axis=1)
    q = 1.0 / odds[valid]
    if method == "proportional":
        out[valid] = q / q.sum(axis=1, keepdims=True)
    else:
        row = _power_row if method == "power" else _shin_row
        out[valid] = np.vstack([row(r) for r in q]) if len(q) else q
    return out
