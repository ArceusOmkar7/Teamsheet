"""
src/models/train_player_models.py
===================================
Phase 4 Player-Level Model Training & Benchmarking Suite.

Trains and evaluates three prediction tasks on the 2024/25 holdout test set:
  1. Player Performance Score (fantasy-style composite metric, regression)
  2. Expected Minutes Played (regression, used for availability weighting)
  3. Goal Involvement Probability (binary classifier: goal or assist in match)

Baselines compared against Ridge, LightGBM, and XGBoost.

Dependent on: splits.py (6-value API), metrics.py, baselines.py
"""

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from xgboost import XGBRegressor
from sklearn.linear_model import Ridge

from src.models.splits import load_player_splits
from src.models.metrics import evaluate_player_performance, evaluate_binary, evaluate_regression
from src.models.baselines import (
    PositionAveragePlayerBaseline,
    RollingAveragePlayerBaseline,
    ExposurePer90PlayerBaseline,
    StartRateAvailabilityBaseline,
)


def train_and_evaluate_player_models():
    """
    Trains and benchmarks player-level prediction models on the 2024/25 holdout test set.

    Returns a dict with keys:
      - 'performance': per-model metrics (mae, rmse, spearman_r, top_5_precision_pct)
      - 'minutes': per-model regression metrics (mae, rmse)
      - 'goal_involvement': per-model binary metrics (roc_auc, pr_auc, f1_score_pct)

    Trained LightGBM model objects are included under 'lgb_model' for downstream use.
    """
    print("=================================================================")
    print("      TRAINING & EVALUATING PLAYER-LEVEL MODELS                  ")
    print("=================================================================")

    # load_player_splits returns: X_train, X_val, X_test, targets, feature_names, X_all_dev
    X_train, X_val, X_test, targets, features, X_all_dev = load_player_splits()

    train_df = targets["train"]["df"]
    val_df   = targets["val"]["df"]
    test_df  = targets["test"]["df"]

    results = {}

    # --------------------------------------------------------------------------
    # 1. PLAYER PERFORMANCE SCORE PREDICTION (Regression)
    #    Label: composite FPL-style score normalised to ~[0, 15]
    # --------------------------------------------------------------------------
    print("\n--- 1. Player Performance Score Models ---")
    y_perf_train = targets["train"]["performance"]
    y_perf_val   = targets["val"]["performance"]
    y_perf_test  = targets["test"]["performance"]

    # Baseline A: mean performance grouped by position (GK / DEF / MID / FWD)
    pos_base = PositionAveragePlayerBaseline().fit(train_df, y_perf_train)
    metrics_pos_test = evaluate_player_performance(y_perf_test, pos_base.predict(test_df), test_df)
    print(f"  [Baseline] Positional Average      -> Test MAE: {metrics_pos_test['mae']}, Spearman r: {metrics_pos_test['spearman_r']}, Top-5 Prec: {metrics_pos_test['top_5_precision_pct']}%")

    # Baseline B: player's own rolling 5-match average performance score
    roll_base = RollingAveragePlayerBaseline()
    metrics_roll_test = evaluate_player_performance(y_perf_test, roll_base.predict(test_df), test_df)
    print(f"  [Baseline] Rolling 5-Match Average -> Test MAE: {metrics_roll_test['mae']}, Spearman r: {metrics_roll_test['spearman_r']}, Top-5 Prec: {metrics_roll_test['top_5_precision_pct']}%")

    # Baseline C: exposure-weighted per-90 performance rate (minutes normalised)
    exp_base = ExposurePer90PlayerBaseline()
    metrics_exp_test = evaluate_player_performance(y_perf_test, exp_base.predict(test_df), test_df)
    print(f"  [Baseline] Exposure Per-90 Form    -> Test MAE: {metrics_exp_test['mae']}, Spearman r: {metrics_exp_test['spearman_r']}, Top-5 Prec: {metrics_exp_test['top_5_precision_pct']}%")

    # ML Model 1: Ridge Regression (L2 regularisation, linear baseline)
    ridge_model = Ridge(alpha=10.0, random_state=42)
    ridge_model.fit(X_train, y_perf_train)
    metrics_ridge_test = evaluate_player_performance(y_perf_test, ridge_model.predict(X_test), test_df)
    print(f"  [ML Model] Ridge Regression        -> Test MAE: {metrics_ridge_test['mae']}, Spearman r: {metrics_ridge_test['spearman_r']}, Top-5 Prec: {metrics_ridge_test['top_5_precision_pct']}%")

    # ML Model 2: LightGBM Regressor (gradient boosted trees, leaf-wise splits)
    lgb_model = LGBMRegressor(
        n_estimators=150, learning_rate=0.03, max_depth=5,
        num_leaves=24, subsample=0.8, colsample_bytree=0.8,
        random_state=42, verbosity=-1
    )
    lgb_model.fit(X_train, y_perf_train)
    metrics_lgb_test = evaluate_player_performance(y_perf_test, lgb_model.predict(X_test), test_df)
    print(f"  [ML Model] LightGBM Regressor      -> Test MAE: {metrics_lgb_test['mae']}, Spearman r: {metrics_lgb_test['spearman_r']}, Top-5 Prec: {metrics_lgb_test['top_5_precision_pct']}%")

    # ML Model 3: XGBoost Regressor (depth-wise splits, alternative to LightGBM)
    xgb_model = XGBRegressor(
        n_estimators=150, learning_rate=0.03, max_depth=5,
        subsample=0.8, colsample_bytree=0.8,
        random_state=42, verbosity=0
    )
    xgb_model.fit(X_train, y_perf_train)
    metrics_xgb_test = evaluate_player_performance(y_perf_test, xgb_model.predict(X_test), test_df)
    print(f"  [ML Model] XGBoost Regressor       -> Test MAE: {metrics_xgb_test['mae']}, Spearman r: {metrics_xgb_test['spearman_r']}, Top-5 Prec: {metrics_xgb_test['top_5_precision_pct']}%")

    results["performance"] = {
        "position_avg":  metrics_pos_test,
        "rolling_avg":   metrics_roll_test,
        "exposure_per90": metrics_exp_test,
        "ridge":         metrics_ridge_test,
        "lightgbm":      metrics_lgb_test,
        "xgboost":       metrics_xgb_test,
        "lgb_model":     lgb_model,
    }

    # --------------------------------------------------------------------------
    # 2. EXPECTED MINUTES PLAYED (Regression)
    #    Used by inference to weight availability and partial-game contributions
    # --------------------------------------------------------------------------
    print("\n--- 2. Expected Minutes Models ---")
    y_min_train = targets["train"]["minutes"]
    y_min_test  = targets["test"]["minutes"]

    # Baseline: player's rolling average minutes from last 5 matches
    metrics_min_base = evaluate_regression(y_min_test, test_df["avg_minutes_last_5"].values)
    print(f"  [Baseline] Rolling Average Minutes -> Test MAE: {metrics_min_base['mae']} mins, RMSE: {metrics_min_base['rmse']} mins")

    # LightGBM Minutes Model
    lgb_min = LGBMRegressor(
        n_estimators=100, learning_rate=0.05, max_depth=5,
        random_state=42, verbosity=-1
    )
    lgb_min.fit(X_train, y_min_train)
    metrics_min_lgb = evaluate_regression(y_min_test, lgb_min.predict(X_test))
    print(f"  [ML Model] LightGBM Minutes        -> Test MAE: {metrics_min_lgb['mae']} mins, RMSE: {metrics_min_lgb['rmse']} mins")

    results["minutes"] = {
        "baseline":  metrics_min_base,
        "lightgbm":  metrics_min_lgb,
        "lgb_model": lgb_min,
    }

    # --------------------------------------------------------------------------
    # 3. GOAL INVOLVEMENT PREDICTION (Binary: scored goal or registered assist)
    # --------------------------------------------------------------------------
    print("\n--- 3. Goal Involvement Binary Models ---")
    y_gi_train = targets["train"]["goal_involvement"]
    y_gi_test  = targets["test"]["goal_involvement"]

    lgb_gi = LGBMClassifier(
        n_estimators=100, learning_rate=0.03, max_depth=5,
        random_state=42, verbosity=-1
    )
    lgb_gi.fit(X_train, y_gi_train)
    prob_gi_lgb = lgb_gi.predict_proba(X_test)[:, 1]
    metrics_gi_lgb = evaluate_binary(y_gi_test, prob_gi_lgb)
    print(f"  [ML Model] LightGBM Goal Involve   -> Test ROC-AUC: {metrics_gi_lgb['roc_auc']}, PR-AUC: {metrics_gi_lgb['pr_auc']}")

    results["goal_involvement"] = {
        "lightgbm":  metrics_gi_lgb,
        "lgb_model": lgb_gi,
    }

    return results


if __name__ == "__main__":
    train_and_evaluate_player_models()
