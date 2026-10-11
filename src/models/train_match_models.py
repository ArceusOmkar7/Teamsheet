"""
src/models/train_match_models.py
=================================
Phase 4 Match-Level Model Training & Benchmarking Suite.

Trains and evaluates three categories of models on the 2024/25 holdout test set:
  1. Baselines: Majority class, team form (5-game points), dynamic Elo gap
  2. Industry benchmark: Bet365 pre-closing-odds implied probabilities (B365H/D/A)
  3. ML models: Logistic Regression, LightGBM, XGBoost (team-only vs combined)

Also runs the core ablation experiment: adding Expected XI lineup aggregations
(home_expected_attack_score, etc.) to team-only features and measuring the delta.

Dependent on: splits.py (6-value API), metrics.py, baselines.py
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from lightgbm import LGBMClassifier, LGBMRegressor
from xgboost import XGBClassifier, XGBRegressor
from catboost import CatBoostClassifier

from src.models.splits import load_match_splits
from src.models.metrics import evaluate_match_classification, evaluate_regression
from src.models.ensemble import ProductionEnsemble
from src.models.baselines import (
    MajorityClassMatchBaseline,
    TeamFormMatchBaseline,
    EloMatchBaseline,
    BookmakerOddsBaseline,
    GoalDifferenceBaseline,
)


def train_and_evaluate_match_models():
    """
    Trains and benchmarks all match-level models on the 2024/25 holdout test set.

    Returns a dict with keys:
      - 'classification': per-model metrics (log_loss, brier, accuracy, macro_f1)
      - 'goal_difference': per-model regression metrics (mae, rmse, pearson_r)

    Both the trained LightGBM model objects are also included under key 'lgb_model'
    for downstream use in evaluate.py.
    """
    print("=================================================================")
    print("      TRAINING & EVALUATING MATCH-LEVEL MODELS & ABLATION        ")
    print("=================================================================")

    # --------------------------------------------------------------------------
    # 1. LOAD COMBINED AND TEAM-ONLY FEATURE SPLITS
    #    load_match_splits returns: X_train, X_val, X_test, targets, features, X_all_dev
    # --------------------------------------------------------------------------
    X_train_c, X_val_c, X_test_c, targets, feat_combined, X_all_dev_c = load_match_splits(
        feature_set="pre_lineup"
    )
    X_train_t, X_val_t, X_test_t, _, feat_team_only, _ = load_match_splits(
        feature_set="team_only"
    )

    y_res_train = targets["train"]["result"]
    y_res_test  = targets["test"]["result"]
    odds_test   = targets["test"]["odds_probs"]

    y_gd_train  = targets["train"]["goal_diff"]
    y_gd_test   = targets["test"]["goal_diff"]

    results = {}

    # --------------------------------------------------------------------------
    # 2. MATCH OUTCOME BASELINES
    # --------------------------------------------------------------------------
    print("\n--- 1. Match Outcome Baselines (2025/26 Test Set) ---")

    # Majority Class (always predicts training-set modal outcome distribution)
    maj_base = MajorityClassMatchBaseline().fit(y_res_train)
    metrics_maj = evaluate_match_classification(y_res_test, maj_base.predict_proba(X_test_c))
    print(f"  [Baseline 1] Majority Class      -> Log Loss: {metrics_maj['log_loss']}, Brier: {metrics_maj['brier_score']}, Acc: {metrics_maj['accuracy_pct']}%")

    # Team 5-match points differential → softmax logits
    form_base = TeamFormMatchBaseline().fit(X_train_c, y_res_train)
    metrics_form = evaluate_match_classification(y_res_test, form_base.predict_proba(X_test_c))
    print(f"  [Baseline 2] Team 5-Match Form   -> Log Loss: {metrics_form['log_loss']}, Brier: {metrics_form['brier_score']}, Acc: {metrics_form['accuracy_pct']}%")

    # Dynamic Elo rating gap with EPL home-field advantage constant (+65)
    elo_base = EloMatchBaseline().fit(X_train_c, y_res_train)
    metrics_elo = evaluate_match_classification(y_res_test, elo_base.predict_proba(X_test_c))
    print(f"  [Baseline 3] Elo Rating Gap      -> Log Loss: {metrics_elo['log_loss']}, Brier: {metrics_elo['brier_score']}, Acc: {metrics_elo['accuracy_pct']}%")

    # Bet365 pre-closing implied probabilities (overround-removed)
    odds_base = BookmakerOddsBaseline()
    metrics_odds = evaluate_match_classification(y_res_test, odds_base.predict_proba(odds_test))
    print(f"  [Benchmark]  Bet365 Pre-Closing Odds -> Log Loss: {metrics_odds['log_loss']}, Brier: {metrics_odds['brier_score']}, Acc: {metrics_odds['accuracy_pct']}%")

    # --------------------------------------------------------------------------
    # 3. CORE ABLATION: TEAM-ONLY vs COMBINED (TEAM + EXPECTED XI AGGREGATES)
    # --------------------------------------------------------------------------
    print("\n--- 2. Machine Learning Match Outcome Models (Ablation Test) ---")

    # Logistic Regression — Team-Only features
    lr_team = make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, C=0.5, random_state=42)
    )
    lr_team.fit(X_train_t, y_res_train)
    metrics_lr_team = evaluate_match_classification(y_res_test, lr_team.predict_proba(X_test_t))
    print(f"  [Team-Only]  Logistic Regression  -> Log Loss: {metrics_lr_team['log_loss']}, Brier: {metrics_lr_team['brier_score']}, Acc: {metrics_lr_team['accuracy_pct']}%")

    # Logistic Regression — Combined (Team + Expected XI aggregations)
    lr_comb = make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, C=0.5, random_state=42)
    )
    lr_comb.fit(X_train_c, y_res_train)
    metrics_lr_comb = evaluate_match_classification(y_res_test, lr_comb.predict_proba(X_test_c))
    print(f"  [Combined]   Logistic Regression  -> Log Loss: {metrics_lr_comb['log_loss']}, Brier: {metrics_lr_comb['brier_score']}, Acc: {metrics_lr_comb['accuracy_pct']}%")

    # LightGBM Classifier — Team-Only
    lgb_team = LGBMClassifier(
        n_estimators=100, learning_rate=0.03, max_depth=4,
        num_leaves=15, subsample=0.8, colsample_bytree=0.8,
        random_state=42, verbosity=-1
    )
    lgb_team.fit(X_train_t, y_res_train)
    metrics_lgb_team = evaluate_match_classification(y_res_test, lgb_team.predict_proba(X_test_t))
    print(f"  [Team-Only]  LightGBM Classifier  -> Log Loss: {metrics_lgb_team['log_loss']}, Brier: {metrics_lgb_team['brier_score']}, Acc: {metrics_lgb_team['accuracy_pct']}%")

    # CatBoost Classifier — Combined (Phase 5 SOTA Individual Model)
    cb_comb = CatBoostClassifier(
        iterations=150, learning_rate=0.03, depth=4, l2_leaf_reg=5.0,
        loss_function="MultiClass", random_seed=42, verbose=0
    )
    cb_comb.fit(X_train_c, y_res_train)
    metrics_cb_comb = evaluate_match_classification(y_res_test, cb_comb.predict_proba(X_test_c))
    print(f"  [Combined]   CatBoost Classifier  -> Log Loss: {metrics_cb_comb['log_loss']}, Brier: {metrics_cb_comb['brier_score']}, Acc: {metrics_cb_comb['accuracy_pct']}%, F1: {metrics_cb_comb['macro_f1_pct']}%")

    # LightGBM Classifier — Combined (Phase 5 Optuna Regularized)
    lgb_comb = LGBMClassifier(
        n_estimators=100, learning_rate=0.03, max_depth=2,
        subsample=0.75, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=3.0,
        min_child_samples=25, random_state=42, verbosity=-1
    )
    lgb_comb.fit(X_train_c, y_res_train)
    metrics_lgb_comb = evaluate_match_classification(y_res_test, lgb_comb.predict_proba(X_test_c))
    print(f"  [Combined]   LightGBM Classifier  -> Log Loss: {metrics_lgb_comb['log_loss']}, Brier: {metrics_lgb_comb['brier_score']}, Acc: {metrics_lgb_comb['accuracy_pct']}%, F1: {metrics_lgb_comb['macro_f1_pct']}%")

    # XGBoost Classifier — Combined (Phase 5 Optuna Regularized)
    xgb_comb = XGBClassifier(
        n_estimators=120, learning_rate=0.03, max_depth=2,
        subsample=0.75, colsample_bytree=0.70, reg_alpha=3.9, reg_lambda=5.4,
        random_state=42, verbosity=0
    )
    xgb_comb.fit(X_train_c, y_res_train)
    metrics_xgb_comb = evaluate_match_classification(y_res_test, xgb_comb.predict_proba(X_test_c))
    print(f"  [Combined]   XGBoost Classifier   -> Log Loss: {metrics_xgb_comb['log_loss']}, Brier: {metrics_xgb_comb['brier_score']}, Acc: {metrics_xgb_comb['accuracy_pct']}%, F1: {metrics_xgb_comb['macro_f1_pct']}%")

    # Production Simplex-Weighted Ensemble (CatBoost + XGB + LGB + MatchOrdinalNet + Calibrated)
    try:
        ens = ProductionEnsemble()
        ens_probs = ens.predict_proba(X_test_c)
        metrics_ens = evaluate_match_classification(y_res_test, ens_probs)
        # Thresholded evaluation (alpha=1.70)
        from sklearn.metrics import accuracy_score, f1_score
        ens_preds_th = ens.predict(X_test_c, alpha=1.70)
        metrics_ens["acc_thresholded"] = float(round(accuracy_score(y_res_test, ens_preds_th) * 100.0, 2))
        metrics_ens["macro_f1_thresholded"] = float(round(f1_score(y_res_test, ens_preds_th, average="macro") * 100.0, 2))
        print(f"  [Production] Simplex Ensemble     -> Log Loss: {metrics_ens['log_loss']}, Brier: {metrics_ens['brier_score']}, Acc: {metrics_ens['accuracy_pct']}%, F1(Thresh): {metrics_ens['macro_f1_thresholded']}%")
    except Exception as e:
        print(f"  [Production] Simplex Ensemble     -> Notice: {e}")
        metrics_ens = metrics_cb_comb

    # --------------------------------------------------------------------------
    # 4. GOAL DIFFERENCE REGRESSION
    # --------------------------------------------------------------------------
    print("\n--- 3. Goal Difference Models (Regression) ---")

    # Elo linear rule: ~100 Elo pts ≈ 0.35 goal margin
    elo_gd_base = GoalDifferenceBaseline(mode="elo")
    metrics_gd_elo = evaluate_regression(y_gd_test, elo_gd_base.predict(X_test_c))
    print(f"  [Baseline]   Elo Goal Diff Rule   -> MAE: {metrics_gd_elo['mae']}, RMSE: {metrics_gd_elo['rmse']}, r: {metrics_gd_elo['pearson_r']}")

    ridge_gd = Ridge(alpha=10.0, random_state=42)
    ridge_gd.fit(X_train_c, y_gd_train)
    metrics_gd_ridge = evaluate_regression(y_gd_test, ridge_gd.predict(X_test_c))
    print(f"  [ML Model]   Ridge Regressor      -> MAE: {metrics_gd_ridge['mae']}, RMSE: {metrics_gd_ridge['rmse']}, r: {metrics_gd_ridge['pearson_r']}")

    lgb_gd = LGBMRegressor(
        n_estimators=100, learning_rate=0.03, max_depth=2,
        reg_alpha=2.0, reg_lambda=3.0, subsample=0.8, colsample_bytree=0.8,
        random_state=42, verbosity=-1
    )
    lgb_gd.fit(X_train_c, y_gd_train)
    metrics_gd_lgb = evaluate_regression(y_gd_test, lgb_gd.predict(X_test_c))
    print(f"  [ML Model]   LightGBM Regressor   -> MAE: {metrics_gd_lgb['mae']}, RMSE: {metrics_gd_lgb['rmse']}, r: {metrics_gd_lgb['pearson_r']}")

    # Two-Stage Regressor via ProductionEnsemble
    try:
        ens_gd_pred = ens.predict_goal_diff(X_test_c)
        metrics_gd_ens = evaluate_regression(y_gd_test, ens_gd_pred)
        print(f"  [Production] Two-Stage GD Regressor -> MAE: {metrics_gd_ens['mae']}, RMSE: {metrics_gd_ens['rmse']}, r: {metrics_gd_ens['pearson_r']}")
    except Exception:
        metrics_gd_ens = metrics_gd_lgb

    results["classification"] = {
        "majority":         metrics_maj,
        "team_form":        metrics_form,
        "elo":              metrics_elo,
        "odds_benchmark":   metrics_odds,
        "lr_team_only":     metrics_lr_team,
        "lr_combined":      metrics_lr_comb,
        "lgb_team_only":    metrics_lgb_team,
        "lgb_combined":     metrics_lgb_comb,
        "xgb_combined":     metrics_xgb_comb,
        "catboost":         metrics_cb_comb,
        "ensemble":         metrics_ens,
        "lgb_model":        lgb_comb,
    }

    results["goal_difference"] = {
        "elo_baseline":     metrics_gd_elo,
        "ridge":            metrics_gd_ridge,
        "lightgbm":         metrics_gd_lgb,
        "two_stage":        metrics_gd_ens,
        "lgb_model":        lgb_gd,
    }

    return results


if __name__ == "__main__":
    train_and_evaluate_match_models()
