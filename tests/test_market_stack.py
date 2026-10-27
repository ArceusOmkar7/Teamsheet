"""Log-linear pooling tests on simulated probabilities (tests only, never training data)."""

import numpy as np
import pytest
from scipy.special import softmax

from src.models.market_stack import LogLinearPool


def _simulate(n, a, b, c, seed=0):
    rng = np.random.default_rng(seed)
    market = softmax(rng.normal([0.4, 0.0, 0.1], 0.8, size=(n, 3)), axis=1)
    model = softmax(np.log(market) + rng.normal(0, 0.5, size=(n, 3)), axis=1)
    logits = a * np.log(market) + b * np.log(model) + np.array([c[0], 0.0, c[1]])
    y = np.array([rng.choice(3, p=p) for p in softmax(logits, axis=1)])
    return market, model, y


def test_pool_recovers_known_weights():
    market, model, y = _simulate(40_000, a=0.8, b=0.3, c=(0.05, -0.1))
    pool = LogLinearPool().fit(market, [model], y)
    assert pool.weights_["market"] == pytest.approx(0.8, abs=0.05)
    assert pool.weights_["models"][0] == pytest.approx(0.3, abs=0.05)
    assert pool.weights_["intercepts"] == pytest.approx([0.05, -0.1], abs=0.04)


def test_uninformative_model_gets_near_zero_weight():
    market, _, y = _simulate(40_000, a=1.0, b=0.0, c=(0.0, 0.0), seed=1)
    noise = softmax(np.random.default_rng(2).normal(size=(len(y), 3)), axis=1)
    pool = LogLinearPool().fit(market, [noise], y)
    assert abs(pool.weights_["models"][0]) < 0.03 and pool.weights_["market"] == pytest.approx(1.0, abs=0.05)


def test_market_only_recalibration_fixes_the_market_weight():
    market, _, y = _simulate(5_000, a=1.0, b=0.0, c=(0.0, 0.0), seed=3)
    pool = LogLinearPool(use_market_weight=False).fit(market, [], y)
    assert pool.weights_["market"] == 1.0 and len(pool.theta_) == 2
    p = pool.predict_proba(market, [])
    expected = softmax(np.log(market) + np.array([pool.theta_[0], 0.0, pool.theta_[1]]), axis=1)
    assert np.allclose(p.sum(axis=1), 1) and np.allclose(p, expected)


def test_zero_probabilities_raise_instead_of_being_clipped():
    market = np.array([[0.5, 0.5, 0.0]])
    with pytest.raises(ValueError, match="strictly positive"):
        LogLinearPool().fit(market, [], np.array([0]))


def test_anchored_pool_fits_only_model_weights_and_reduces_to_the_market():
    market, model, y = _simulate(40_000, a=1.0, b=0.3, c=(0.0, 0.0), seed=4)
    pool = LogLinearPool(use_market_weight=False, use_intercepts=False).fit(market, [model], y)
    assert len(pool.theta_) == 1 and pool.weights_["models"][0] == pytest.approx(0.3, abs=0.05)
    pool.theta_ = np.zeros(1)
    assert np.allclose(pool.predict_proba(market, [model]), market)
