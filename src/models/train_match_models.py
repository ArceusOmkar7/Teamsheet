import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from lightgbm import LGBMClassifier, LGBMRegressor
from xgboost import XGBClassifier, XGBRegressor
from src.models.splits import load_match_splits
from src.models.metrics import evaluate_match_classification, evaluate_regression
from src.models.baselines import (
    MajorityClassMatchBaseline,
    TeamFormMatchBaseline,
    EloMatchBaseline,
    BookmakerOddsBaseline,
    GoalDifferenceBaseline
)

def train_and_evaluate_match_models():
    """
    Trains and benchmarks all match-level models:
    1. Match Outcome (Multi-class H/D/A: Baselines vs LogReg vs LightGBM vs XGBoost)
    2. Goal Difference (Regression: Baselines vs Ridge vs LightGBM vs XGBoost)
    3. The Core Ablation Experiment: Team-Only Features vs Combined (Team + Expected XI Aggregates)
    """
    print("=================================================================")
    print("      TRAINING & EVALUATING MATCH-LEVEL MODELS & ABLATION        ")
    print("=================================================================")
    
    # --------------------------------------------------------------------------
    # 1. LOAD COMBINED FEATURE SET
    # --------------------------------------------------------------------------
    (X_train_c, X_val_c, X_test_c), targets, feat_combined = load_match_splits(feature_set="combined")
    (X_train_t, X_val_t, X_test_t), _, feat_team_only = load_match_splits(feature_set="team_only")
    
    y_res_train = targets["train"]["result"]
    y_res_val = targets["val"]["result"]
    y_res_test = targets["test"]["result"]
    odds_test = targets["test"]["odds_probs"]
    
    y_gd_train = targets["train"]["goal_diff"]
    y_gd_test = targets["test"]["goal_diff"]
    
    results = {}
    
    print("\n--- 1. Match Outcome Baselines (2024/25 Test Set) ---")
    
    # Baseline 1: Majority Class (Home Win)
    maj_base = MajorityClassMatchBaseline().fit(y_res_train)
    prob_maj_test = maj_base.predict_proba(X_test_c)
    metrics_maj = evaluate_match_classification(y_res_test, prob_maj_test)
    print(f"  [Baseline 1] Majority Class      -> Log Loss: {metrics_maj['log_loss']}, Brier: {metrics_maj['brier_score']}, Acc: {metrics_maj['accuracy_pct']}%")
    
    # Baseline 2: Team Form (Last 5 points)
    form_base = TeamFormMatchBaseline().fit(X_train_c, y_res_train)
    prob_form_test = form_base.predict_proba(X_test_c)
    metrics_form = evaluate_match_classification(y_res_test, prob_form_test)
    print(f"  [Baseline 2] Team 5-Match Form   -> Log Loss: {metrics_form['log_loss']}, Brier: {metrics_form['brier_score']}, Acc: {metrics_form['accuracy_pct']}%")
    
    # Baseline 3: Elo Rating Difference
    elo_base = EloMatchBaseline().fit(X_train_c, y_res_train)
    prob_elo_test = elo_base.predict_proba(X_test_c)
    metrics_elo = evaluate_match_classification(y_res_test, prob_elo_test)
    print(f"  [Baseline 3] Elo Rating Gap      -> Log Loss: {metrics_elo['log_loss']}, Brier: {metrics_elo['brier_score']}, Acc: {metrics_elo['accuracy_pct']}%")
    
    # Baseline 4: Bet365 Closing Odds (Industry Benchmark)
    odds_base = BookmakerOddsBaseline()
    prob_odds_test = odds_base.predict_proba(odds_test)
    metrics_odds = evaluate_match_classification(y_res_test, prob_odds_test)
    print(f"  [Benchmark]  Bet365 Closing Odds -> Log Loss: {metrics_odds['log_loss']}, Brier: {metrics_odds['brier_score']}, Acc: {metrics_odds['accuracy_pct']}%")
    
    # --------------------------------------------------------------------------
    # 2. THE CORE ABLATION EXPERIMENT: TEAM-ONLY VS COMBINED
    # --------------------------------------------------------------------------
    print("\n--- 2. Machine Learning Match Outcome Models (Ablation Test) ---")
    
    # Model A1: Logistic Regression (Team-Only) with StandardScaler
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    
    lr_team = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.5, random_state=42))
    lr_team.fit(X_train_t, y_res_train)
    prob_lr_team = lr_team.predict_proba(X_test_t)
    metrics_lr_team = evaluate_match_classification(y_res_test, prob_lr_team)
    print(f"  [Team-Only]  Logistic Regression  -> Log Loss: {metrics_lr_team['log_loss']}, Brier: {metrics_lr_team['brier_score']}, Acc: {metrics_lr_team['accuracy_pct']}%")
    
    # Model B1: Logistic Regression (Combined Team + Lineup Aggregations) with StandardScaler
    lr_comb = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.5, random_state=42))
    lr_comb.fit(X_train_c, y_res_train)
    prob_lr_comb = lr_comb.predict_proba(X_test_c)
    metrics_lr_comb = evaluate_match_classification(y_res_test, prob_lr_comb)
    print(f"  [Combined]   Logistic Regression  -> Log Loss: {metrics_lr_comb['log_loss']}, Brier: {metrics_lr_comb['brier_score']}, Acc: {metrics_lr_comb['accuracy_pct']}%")
    
    # Model A2: LightGBM Classifier (Team-Only)
    lgb_team = LGBMClassifier(
        n_estimators=100,
        learning_rate=0.03,
        max_depth=4,
        num_leaves=15,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=-1
    )
    lgb_team.fit(X_train_t, y_res_train)
    prob_lgb_team = lgb_team.predict_proba(X_test_t)
    metrics_lgb_team = evaluate_match_classification(y_res_test, prob_lgb_team)
    print(f"  [Team-Only]  LightGBM Classifier  -> Log Loss: {metrics_lgb_team['log_loss']}, Brier: {metrics_lgb_team['brier_score']}, Acc: {metrics_lgb_team['accuracy_pct']}%")
    
    # Model B2: LightGBM Classifier (Combined Team + Lineup Aggregations)
    lgb_comb = LGBMClassifier(
        n_estimators=100,
        learning_rate=0.03,
        max_depth=4,
        num_leaves=15,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=-1
    )
    lgb_comb.fit(X_train_c, y_res_train)
    prob_lgb_comb = lgb_comb.predict_proba(X_test_c)
    metrics_lgb_comb = evaluate_match_classification(y_res_test, prob_lgb_comb)
    print(f"  [Combined]   LightGBM Classifier  -> Log Loss: {metrics_lgb_comb['log_loss']}, Brier: {metrics_lgb_comb['brier_score']}, Acc: {metrics_lgb_comb['accuracy_pct']}%")
    
    # Model B3: XGBoost Classifier (Combined Team + Lineup Aggregations)
    xgb_comb = XGBClassifier(
        n_estimators=100,
        learning_rate=0.03,
        max_depth=3,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=0
    )
    xgb_comb.fit(X_train_c, y_res_train)
    prob_xgb_comb = xgb_comb.predict_proba(X_test_c)
    metrics_xgb_comb = evaluate_match_classification(y_res_test, prob_xgb_comb)
    print(f"  [Combined]   XGBoost Classifier   -> Log Loss: {metrics_xgb_comb['log_loss']}, Brier: {metrics_xgb_comb['brier_score']}, Acc: {metrics_xgb_comb['accuracy_pct']}%")
    
    # --------------------------------------------------------------------------
    # 3. GOAL DIFFERENCE REGRESSION
    # --------------------------------------------------------------------------
    print("\n--- 3. Goal Difference Models (Regression) ---")
    
    # Baseline: Elo Goal Difference Linear
    elo_gd_base = GoalDifferenceBaseline(mode="elo")
    pred_gd_elo = elo_gd_base.predict(X_test_c)
    metrics_gd_elo = evaluate_regression(y_gd_test, pred_gd_elo)
    print(f"  [Baseline]   Elo Goal Diff Rule   -> MAE: {metrics_gd_elo['mae']}, RMSE: {metrics_gd_elo['rmse']}, r: {metrics_gd_elo['pearson_r']}")
    
    # Ridge Regression (Combined)
    ridge_gd = Ridge(alpha=10.0, random_state=42)
    ridge_gd.fit(X_train_c, y_gd_train)
    pred_gd_ridge = ridge_gd.predict(X_test_c)
    metrics_gd_ridge = evaluate_regression(y_gd_test, pred_gd_ridge)
    print(f"  [ML Model]   Ridge Regressor      -> MAE: {metrics_gd_ridge['mae']}, RMSE: {metrics_gd_ridge['rmse']}, r: {metrics_gd_ridge['pearson_r']}")
    
    # LightGBM Regressor (Combined)
    lgb_gd = LGBMRegressor(
        n_estimators=100,
        learning_rate=0.03,
        max_depth=4,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=-1
    )
    lgb_gd.fit(X_train_c, y_gd_train)
    pred_gd_lgb = lgb_gd.predict(X_test_c)
    metrics_gd_lgb = evaluate_regression(y_gd_test, pred_gd_lgb)
    print(f"  [ML Model]   LightGBM Regressor   -> MAE: {metrics_gd_lgb['mae']}, RMSE: {metrics_gd_lgb['rmse']}, r: {metrics_gd_lgb['pearson_r']}")
    
    results["classification"] = {
        "majority": metrics_maj,
        "team_form": metrics_form,
        "elo": metrics_elo,
        "odds_benchmark": metrics_odds,
        "lr_team_only": metrics_lr_team,
        "lr_combined": metrics_lr_comb,
        "lgb_team_only": metrics_lgb_team,
        "lgb_combined": metrics_lgb_comb,
        "xgb_combined": metrics_xgb_comb,
        "lgb_model": lgb_comb
    }
    
    results["goal_difference"] = {
        "elo_baseline": metrics_gd_elo,
        "ridge": metrics_gd_ridge,
        "lightgbm": metrics_gd_lgb,
        "lgb_model": lgb_gd
    }
    
    return results

if __name__ == "__main__":
    train_and_evaluate_match_models()
