import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from xgboost import XGBRegressor
from sklearn.linear_model import Ridge
from src.models.splits import load_player_splits
from src.models.metrics import evaluate_player_performance, evaluate_binary, evaluate_regression
from src.models.baselines import PositionAveragePlayerBaseline, RollingAveragePlayerBaseline, ExposurePer90PlayerBaseline, StartRateAvailabilityBaseline

def train_and_evaluate_player_models():
    """
    Trains and benchmarks all player-level models:
    1. Availability Model (P(plays))
    2. Expected Minutes Model
    3. Performance Score Model (Baselines vs Ridge vs LightGBM vs XGBoost)
    """
    print("=================================================================")
    print("      TRAINING & EVALUATING PLAYER-LEVEL MODELS                  ")
    print("=================================================================")
    
    (X_train, X_val, X_test), targets, features = load_player_splits()
    
    train_df = targets["train"]["df"]
    val_df = targets["val"]["df"]
    test_df = targets["test"]["df"]
    
    results = {}
    
    # --------------------------------------------------------------------------
    # 1. PLAYER PERFORMANCE SCORE PREDICTION
    # --------------------------------------------------------------------------
    print("\n--- 1. Player Performance Score Models ---")
    y_perf_train = targets["train"]["performance"]
    y_perf_val = targets["val"]["performance"]
    y_perf_test = targets["test"]["performance"]
    
    # Baseline A: Position Group Average
    pos_base = PositionAveragePlayerBaseline().fit(train_df, y_perf_train)
    pred_pos_val = pos_base.predict(val_df)
    pred_pos_test = pos_base.predict(test_df)
    metrics_pos_test = evaluate_player_performance(y_perf_test, pred_pos_test, test_df)
    print(f"  [Baseline] Positional Average      -> Test MAE: {metrics_pos_test['mae']}, Spearman r: {metrics_pos_test['spearman_r']}, Top-5 Prec: {metrics_pos_test['top_5_precision_pct']}%")
    
    # Baseline B: Rolling 5-Match Average
    roll_base = RollingAveragePlayerBaseline()
    pred_roll_val = roll_base.predict(val_df)
    pred_roll_test = roll_base.predict(test_df)
    metrics_roll_test = evaluate_player_performance(y_perf_test, pred_roll_test, test_df)
    print(f"  [Baseline] Rolling 5-Match Average -> Test MAE: {metrics_roll_test['mae']}, Spearman r: {metrics_roll_test['spearman_r']}, Top-5 Prec: {metrics_roll_test['top_5_precision_pct']}%")
    
    # Baseline C: Exposure-Weighted Per-90
    exp_base = ExposurePer90PlayerBaseline()
    pred_exp_test = exp_base.predict(test_df)
    metrics_exp_test = evaluate_player_performance(y_perf_test, pred_exp_test, test_df)
    print(f"  [Baseline] Exposure Per-90 Form    -> Test MAE: {metrics_exp_test['mae']}, Spearman r: {metrics_exp_test['spearman_r']}, Top-5 Prec: {metrics_exp_test['top_5_precision_pct']}%")
    
    # ML Model 1: Ridge Regression
    ridge_model = Ridge(alpha=10.0, random_state=42)
    ridge_model.fit(X_train, y_perf_train)
    pred_ridge_test = ridge_model.predict(X_test)
    metrics_ridge_test = evaluate_player_performance(y_perf_test, pred_ridge_test, test_df)
    print(f"  [ML Model] Ridge Regression        -> Test MAE: {metrics_ridge_test['mae']}, Spearman r: {metrics_ridge_test['spearman_r']}, Top-5 Prec: {metrics_ridge_test['top_5_precision_pct']}%")
    
    # ML Model 2: LightGBM Regressor
    lgb_model = LGBMRegressor(
        n_estimators=150,
        learning_rate=0.03,
        max_depth=5,
        num_leaves=24,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=-1
    )
    lgb_model.fit(X_train, y_perf_train)
    pred_lgb_val = lgb_model.predict(X_val)
    pred_lgb_test = lgb_model.predict(X_test)
    metrics_lgb_test = evaluate_player_performance(y_perf_test, pred_lgb_test, test_df)
    print(f"  [ML Model] LightGBM Regressor      -> Test MAE: {metrics_lgb_test['mae']}, Spearman r: {metrics_lgb_test['spearman_r']}, Top-5 Prec: {metrics_lgb_test['top_5_precision_pct']}%")
    
    # ML Model 3: XGBoost Regressor
    xgb_model = XGBRegressor(
        n_estimators=150,
        learning_rate=0.03,
        max_depth=5,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=0
    )
    xgb_model.fit(X_train, y_perf_train)
    pred_xgb_test = xgb_model.predict(X_test)
    metrics_xgb_test = evaluate_player_performance(y_perf_test, pred_xgb_test, test_df)
    print(f"  [ML Model] XGBoost Regressor       -> Test MAE: {metrics_xgb_test['mae']}, Spearman r: {metrics_xgb_test['spearman_r']}, Top-5 Prec: {metrics_xgb_test['top_5_precision_pct']}%")
    
    results["performance"] = {
        "position_avg": metrics_pos_test,
        "rolling_avg": metrics_roll_test,
        "exposure_per90": metrics_exp_test,
        "ridge": metrics_ridge_test,
        "lightgbm": metrics_lgb_test,
        "xgboost": metrics_xgb_test,
        "lgb_model": lgb_model
    }
    
    # --------------------------------------------------------------------------
    # 2. EXPECTED MINUTES PREDICTION
    # --------------------------------------------------------------------------
    print("\n--- 2. Expected Minutes Models ---")
    y_min_train = targets["train"]["minutes"]
    y_min_test = targets["test"]["minutes"]
    
    # Baseline: Rolling average minutes
    pred_min_base = test_df["avg_minutes_last_5"].values
    metrics_min_base = evaluate_regression(y_min_test, pred_min_base)
    print(f"  [Baseline] Rolling Average Minutes -> Test MAE: {metrics_min_base['mae']} mins, RMSE: {metrics_min_base['rmse']} mins")
    
    # LightGBM Minutes Model
    lgb_min = LGBMRegressor(n_estimators=100, learning_rate=0.05, max_depth=5, random_state=42, verbosity=-1)
    lgb_min.fit(X_train, y_min_train)
    pred_min_lgb = lgb_min.predict(X_test)
    metrics_min_lgb = evaluate_regression(y_min_test, pred_min_lgb)
    print(f"  [ML Model] LightGBM Minutes        -> Test MAE: {metrics_min_lgb['mae']} mins, RMSE: {metrics_min_lgb['rmse']} mins")
    
    results["minutes"] = {
        "baseline": metrics_min_base,
        "lightgbm": metrics_min_lgb,
        "lgb_model": lgb_min
    }

    # --------------------------------------------------------------------------
    # 3. GOAL INVOLVEMENT PREDICTION
    # --------------------------------------------------------------------------
    print("\n--- 3. Goal Involvement Binary Models ---")
    y_gi_train = targets["train"]["goal_involvement"]
    y_gi_test = targets["test"]["goal_involvement"]
    
    lgb_gi = LGBMClassifier(n_estimators=100, learning_rate=0.03, max_depth=5, random_state=42, verbosity=-1)
    lgb_gi.fit(X_train, y_gi_train)
    prob_gi_lgb = lgb_gi.predict_proba(X_test)[:, 1]
    metrics_gi_lgb = evaluate_binary(y_gi_test, prob_gi_lgb)
    print(f"  [ML Model] LightGBM Goal Involve   -> Test ROC-AUC: {metrics_gi_lgb['roc_auc']}, PR-AUC: {metrics_gi_lgb['pr_auc']}")
    
    results["goal_involvement"] = {
        "lightgbm": metrics_gi_lgb,
        "lgb_model": lgb_gi
    }

    return results

if __name__ == "__main__":
    train_and_evaluate_player_models()
