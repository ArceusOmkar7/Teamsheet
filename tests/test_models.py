import pytest
import numpy as np
import pandas as pd
from src.models.splits import load_match_splits, load_player_splits
from src.models.metrics import multi_class_brier_score, evaluate_match_classification, evaluate_player_performance
from src.models.baselines import MajorityClassMatchBaseline, EloMatchBaseline, TeamFormMatchBaseline

def test_time_split_isolation():
    """Verifies that time splits have zero date overlap and strictly monotonic temporal bounds."""
    X_train, X_val, X_test, targets, features, X_all_dev = load_match_splits(feature_set="pre_lineup")
    
    train_dates = pd.to_datetime(targets["train"]["df"]["date"])
    val_dates = pd.to_datetime(targets["val"]["df"]["date"])
    test_dates = pd.to_datetime(targets["test"]["df"]["date"])
    
    assert train_dates.max() < val_dates.min(), "Train and Validation dates overlap!"
    assert val_dates.max() < test_dates.min(), "Validation and Test dates overlap!"
    assert len(X_train) == 1140, f"Expected 1140 train matches, got {len(X_train)}"
    assert len(X_val) == 380, f"Expected 380 val matches, got {len(X_val)}"
    assert len(X_test) == 380, f"Expected 380 test matches, got {len(X_test)}"
    assert len(X_all_dev) == 1520, f"Expected 1520 all_dev matches, got {len(X_all_dev)}"

def test_match_probability_simplex_constraints():
    """Verifies that all match baseline predictions sum to 1.0 and lie in [0, 1]."""
    X_train, X_val, X_test, targets, features, _ = load_match_splits(feature_set="pre_lineup")
    y_train = targets["train"]["result"]
    
    baselines = [
        MajorityClassMatchBaseline().fit(y_train),
        TeamFormMatchBaseline().fit(X_train, y_train),
        EloMatchBaseline().fit(X_train, y_train)
    ]
    
    for b in baselines:
        probs = b.predict_proba(X_test)
        assert probs.shape == (380, 3), f"Shape mismatch: {probs.shape}"
        assert (probs >= 0.0).all() and (probs <= 1.0).all(), "Probabilities outside [0, 1]!"
        assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-4).all(), "Probabilities do not sum to 1.0!"

def test_metric_calculation_accuracy():
    """Tests metric functions against known synthetic cases."""
    y_true = np.array([0, 1, 2])
    y_prob_perf = np.array([
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0]
    ])
    brier_perf = multi_class_brier_score(y_true, y_prob_perf)
    assert brier_perf == 0.0, f"Perfect Brier score should be 0.0, got {brier_perf}"
    
    y_p_true = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    y_p_pred = np.array([1.1, 2.1, 3.1, 4.1, 5.1])
    meta_df = pd.DataFrame({"match_id": ["M1"] * 5})
    res = evaluate_player_performance(y_p_true, y_p_pred, meta_df)
    assert res["mae"] == 0.1, f"Expected MAE 0.1, got {res['mae']}"
    assert res["spearman_r"] == 1.0, f"Expected perfect Spearman r 1.0, got {res['spearman_r']}"

def test_player_split_shapes():
    """Verifies that player splits have correct dimensions across all 5 seasons."""
    X_train, X_val, X_test, targets, features, X_all_dev = load_player_splits()
    
    assert len(X_train) == 32223, f"Expected 32223 train player records, got {len(X_train)}"
    assert len(X_val) == 11384, f"Expected 11384 val player records, got {len(X_val)}"
    assert len(X_test) == 11567, f"Expected 11567 test player records, got {len(X_test)}"
    assert len(X_all_dev) == 43607, f"Expected 43607 all_dev player records, got {len(X_all_dev)}"

def test_production_ensemble():
    """Verifies that ProductionEnsemble initializes and outputs valid probabilities, predictions, and goal diffs."""
    from src.models.ensemble import ProductionEnsemble
    ens = ProductionEnsemble()
    assert ens.catboost_model is not None
    assert ens.xgboost_model is not None
    assert ens.lightgbm_model is not None
    assert ens.ordinal_net is not None
    assert len(ens.weights) == 4
    assert np.isclose(sum(ens.weights), 1.0)
    
    # Test inference on synthetic 61-feature inputs
    X_syn = np.random.randn(5, 61)
    probs = ens.predict_proba(X_syn)
    assert probs.shape == (5, 3)
    assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-5).all()
    assert (probs >= 0.0).all() and (probs <= 1.0).all()
    
    preds = ens.predict(X_syn, alpha=1.70)
    assert preds.shape == (5,)
    assert set(preds).issubset({0, 1, 2})
    
    gd = ens.predict_goal_diff(X_syn)
    assert gd.shape == (5,)
