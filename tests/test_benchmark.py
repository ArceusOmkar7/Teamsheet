"""
tests/test_benchmark.py
========================
Scoring rules used by src/models/benchmark.py, checked against hand-computed values.
"""

import numpy as np

from src.models.benchmark import log_loss_per_match, paired_bootstrap, rps_per_match
from src.models.poisson_baseline import _outcome_probs


def test_rps_hand_computed():
    P = np.array([[0.5, 0.3, 0.2], [1.0, 0.0, 0.0]])
    y = np.array([2, 0])
    # match 1: cum P = (0.5, 0.8), cum Y = (0, 0) -> 0.5 * (0.25 + 0.64) = 0.445; match 2 perfect -> 0
    assert np.allclose(rps_per_match(P, y), [0.445, 0.0])


def test_rps_penalises_distance_on_ordinal_scale():
    y = np.array([0])
    near = rps_per_match(np.array([[0.0, 1.0, 0.0]]), y)   # predicted draw when home won
    far = rps_per_match(np.array([[0.0, 0.0, 1.0]]), y)    # predicted away win
    assert far > near


def test_log_loss_and_bootstrap_sign():
    y = np.array([0, 1, 2] * 50)
    good = np.eye(3)[y] * 0.7 + 0.1
    bad = np.full((len(y), 3), 1 / 3)
    diff, ci = paired_bootstrap(log_loss_per_match(good, y), log_loss_per_match(bad, y))
    assert diff < 0 and ci[1] < 0


def test_poisson_outcome_probs_sum_to_one_and_favour_stronger_side():
    p = _outcome_probs(2.0, 0.8)
    assert np.isclose(p.sum(), 1.0) and p[0] > p[2]
