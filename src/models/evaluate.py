"""
src/models/evaluate.py
=======================
Phase 4 Evaluation Orchestrator.

Entry-point script that runs the complete benchmarking suite and prints
four formatted comparison tables to stdout:
  1. Match Outcome (1X2) — Baselines vs ML models vs Bet365 odds benchmark
  2. Goal Difference (Regression) — Baselines vs Ridge vs LightGBM
  3. Player Performance Score — Baselines vs Ridge vs LightGBM vs XGBoost
  4. Ablation Summary — Team-Only vs Combined feature set delta

Delegates all model training to train_match_models.py and train_player_models.py.
Run directly:  uv run python -m src.models.evaluate
"""

import pandas as pd
import numpy as np
from src.models.train_match_models import train_and_evaluate_match_models
from src.models.train_player_models import train_and_evaluate_player_models

def run_full_evaluation():
    """
    Executes complete end-to-end evaluation and prints comprehensive benchmarking reports.
    """
    match_results = train_and_evaluate_match_models()
    player_results = train_and_evaluate_player_models()
    
    print("\n" + "=" * 80)
    print("           COMPREHENSIVE BENCHMARKING REPORT (2025/26 HOLDOUT TEST SET)   ")
    print("=" * 80)
    
    # 1. Match Outcome Table
    print("\n--- 1. MATCH OUTCOME (1X2 PROBABILITIES) BENCHMARKING ---")
    mc = match_results["classification"]
    match_rows = [
        {"Model / Benchmark": "Majority Class Baseline", "Type": "Baseline", "Log Loss": mc["majority"]["log_loss"], "Brier Score": mc["majority"]["brier_score"], "Accuracy": f"{mc['majority']['accuracy_pct']}%", "Macro F1": f"{mc['majority']['macro_f1_pct']}%"},
        {"Model / Benchmark": "Team 5-Match Form Baseline", "Type": "Baseline", "Log Loss": mc["team_form"]["log_loss"], "Brier Score": mc["team_form"]["brier_score"], "Accuracy": f"{mc['team_form']['accuracy_pct']}%", "Macro F1": f"{mc['team_form']['macro_f1_pct']}%"},
        {"Model / Benchmark": "Dynamic Elo Gap Baseline", "Type": "Baseline", "Log Loss": mc["elo"]["log_loss"], "Brier Score": mc["elo"]["brier_score"], "Accuracy": f"{mc['elo']['accuracy_pct']}%", "Macro F1": f"{mc['elo']['macro_f1_pct']}%"},
        {"Model / Benchmark": "Bet365 Pre-Closing Odds Benchmark", "Type": "Industry Benchmark", "Log Loss": mc["odds_benchmark"]["log_loss"], "Brier Score": mc["odds_benchmark"]["brier_score"], "Accuracy": f"{mc['odds_benchmark']['accuracy_pct']}%", "Macro F1": f"{mc['odds_benchmark']['macro_f1_pct']}%"},
        {"Model / Benchmark": "Logistic Regression (Team-Only)", "Type": "ML (Team-Only)", "Log Loss": mc["lr_team_only"]["log_loss"], "Brier Score": mc["lr_team_only"]["brier_score"], "Accuracy": f"{mc['lr_team_only']['accuracy_pct']}%", "Macro F1": f"{mc['lr_team_only']['macro_f1_pct']}%"},
        {"Model / Benchmark": "Logistic Regression (Combined)", "Type": "ML (Combined)", "Log Loss": mc["lr_combined"]["log_loss"], "Brier Score": mc["lr_combined"]["brier_score"], "Accuracy": f"{mc['lr_combined']['accuracy_pct']}%", "Macro F1": f"{mc['lr_combined']['macro_f1_pct']}%"},
        {"Model / Benchmark": "LightGBM Classifier (Team-Only)", "Type": "ML (Team-Only)", "Log Loss": mc["lgb_team_only"]["log_loss"], "Brier Score": mc["lgb_team_only"]["brier_score"], "Accuracy": f"{mc['lgb_team_only']['accuracy_pct']}%", "Macro F1": f"{mc['lgb_team_only']['macro_f1_pct']}%"},
        {"Model / Benchmark": "LightGBM Classifier (Combined)", "Type": "ML (Combined)", "Log Loss": mc["lgb_combined"]["log_loss"], "Brier Score": mc["lgb_combined"]["brier_score"], "Accuracy": f"{mc['lgb_combined']['accuracy_pct']}%", "Macro F1": f"{mc['lgb_combined']['macro_f1_pct']}%"},
        {"Model / Benchmark": "XGBoost Classifier (Combined)", "Type": "ML (Combined)", "Log Loss": mc["xgb_combined"]["log_loss"], "Brier Score": mc["xgb_combined"]["brier_score"], "Accuracy": f"{mc['xgb_combined']['accuracy_pct']}%", "Macro F1": f"{mc['xgb_combined']['macro_f1_pct']}%"},
    ]
    if "catboost" in mc:
        match_rows.append({"Model / Benchmark": "CatBoost Classifier (Phase 5 SOTA)", "Type": "Modern GBDT", "Log Loss": mc["catboost"]["log_loss"], "Brier Score": mc["catboost"]["brier_score"], "Accuracy": f"{mc['catboost']['accuracy_pct']}%", "Macro F1": f"{mc['catboost']['macro_f1_pct']}%"})
    if "ensemble" in mc:
        match_rows.append({"Model / Benchmark": "Simplex Ensemble (Calibrated)", "Type": "Production Ensemble", "Log Loss": mc["ensemble"]["log_loss"], "Brier Score": mc["ensemble"]["brier_score"], "Accuracy": f"{mc['ensemble']['accuracy_pct']}%", "Macro F1": f"{mc['ensemble']['macro_f1_pct']}%"})
        if "macro_f1_thresholded" in mc["ensemble"]:
            match_rows.append({"Model / Benchmark": "Simplex Ensemble (Draw Threshold alpha=1.70)", "Type": "Decision-Theoretic", "Log Loss": mc["ensemble"]["log_loss"], "Brier Score": mc["ensemble"]["brier_score"], "Accuracy": f"{mc['ensemble']['acc_thresholded']}%", "Macro F1": f"{mc['ensemble']['macro_f1_thresholded']}%"})

    df_match = pd.DataFrame(match_rows)
    print(df_match.to_string(index=False))
    
    # 2. Goal Difference Table
    print("\n--- 2. GOAL DIFFERENCE (SCORELINE REGRESSION) BENCHMARKING ---")
    gd = match_results["goal_difference"]
    gd_rows = [
        {"Model / Benchmark": "Elo Difference Linear Rule", "Type": "Baseline", "MAE": gd["elo_baseline"]["mae"], "RMSE": gd["elo_baseline"]["rmse"], "Pearson r": gd["elo_baseline"]["pearson_r"]},
        {"Model / Benchmark": "Ridge Regressor (Combined)", "Type": "ML", "MAE": gd["ridge"]["mae"], "RMSE": gd["ridge"]["rmse"], "Pearson r": gd["ridge"]["pearson_r"]},
        {"Model / Benchmark": "LightGBM Regressor (Combined)", "Type": "ML", "MAE": gd["lightgbm"]["mae"], "RMSE": gd["lightgbm"]["rmse"], "Pearson r": gd["lightgbm"]["pearson_r"]}
    ]
    if "two_stage" in gd:
        gd_rows.append({"Model / Benchmark": "Two-Stage GD Regressor (Production)", "Type": "Production ML", "MAE": gd["two_stage"]["mae"], "RMSE": gd["two_stage"]["rmse"], "Pearson r": gd["two_stage"]["pearson_r"]})
    df_gd = pd.DataFrame(gd_rows)
    print(df_gd.to_string(index=False))
    
    # 3. Player Performance Table
    print("\n--- 3. PLAYER PERFORMANCE SCORE BENCHMARKING ---")
    pp = player_results["performance"]
    perf_rows = [
        {"Model / Benchmark": "Positional Group Average", "Type": "Baseline", "MAE": pp["position_avg"]["mae"], "RMSE": pp["position_avg"]["rmse"], "Spearman r": pp["position_avg"]["spearman_r"], "Top-5 Precision": f"{pp['position_avg']['top_5_precision_pct']}%"},
        {"Model / Benchmark": "Rolling 5-Match Average", "Type": "Baseline", "MAE": pp["rolling_avg"]["mae"], "RMSE": pp["rolling_avg"]["rmse"], "Spearman r": pp["rolling_avg"]["spearman_r"], "Top-5 Precision": f"{pp['rolling_avg']['top_5_precision_pct']}%"},
        {"Model / Benchmark": "Exposure Per-90 Rate", "Type": "Baseline", "MAE": pp["exposure_per90"]["mae"], "RMSE": pp["exposure_per90"]["rmse"], "Spearman r": pp["exposure_per90"]["spearman_r"], "Top-5 Precision": f"{pp['exposure_per90']['top_5_precision_pct']}%"},
        {"Model / Benchmark": "Ridge Regression", "Type": "ML", "MAE": pp["ridge"]["mae"], "RMSE": pp["ridge"]["rmse"], "Spearman r": pp["ridge"]["spearman_r"], "Top-5 Precision": f"{pp['ridge']['top_5_precision_pct']}%"},
        {"Model / Benchmark": "LightGBM Regressor", "Type": "ML", "MAE": pp["lightgbm"]["mae"], "RMSE": pp["lightgbm"]["rmse"], "Spearman r": pp["lightgbm"]["spearman_r"], "Top-5 Precision": f"{pp['lightgbm']['top_5_precision_pct']}%"},
        {"Model / Benchmark": "XGBoost Regressor", "Type": "ML", "MAE": pp["xgboost"]["mae"], "RMSE": pp["xgboost"]["rmse"], "Spearman r": pp["xgboost"]["spearman_r"], "Top-5 Precision": f"{pp['xgboost']['top_5_precision_pct']}%"},
    ]
    df_perf = pd.DataFrame(perf_rows)
    print(df_perf.to_string(index=False))
    
    # 4. Ablation Analysis Summary
    print("\n--- 4. THE ABLATION EXPERIMENT: TEAM-ONLY VS COMBINED ---")
    logloss_imp = round((mc["lgb_team_only"]["log_loss"] - mc["lgb_combined"]["log_loss"]) / mc["lgb_team_only"]["log_loss"] * 100.0, 2)
    brier_imp = round((mc["lgb_team_only"]["brier_score"] - mc["lgb_combined"]["brier_score"]) / mc["lgb_team_only"]["brier_score"] * 100.0, 2)
    acc_diff = round(mc["lgb_combined"]["accuracy_pct"] - mc["lgb_team_only"]["accuracy_pct"], 2)
    
    print(f"  Team-Only LightGBM Log Loss:  {mc['lgb_team_only']['log_loss']}  --> Combined: {mc['lgb_combined']['log_loss']} ({'+' if logloss_imp > 0 else ''}{logloss_imp}% improvement)")
    print(f"  Team-Only LightGBM Brier:     {mc['lgb_team_only']['brier_score']}  --> Combined: {mc['lgb_combined']['brier_score']} ({'+' if brier_imp > 0 else ''}{brier_imp}% improvement)")
    print(f"  Team-Only LightGBM Accuracy:  {mc['lgb_team_only']['accuracy_pct']}% --> Combined: {mc['lgb_combined']['accuracy_pct']}% ({'+' if acc_diff > 0 else ''}{acc_diff}% difference)")
    
    return {
        "match_results": match_results,
        "player_results": player_results,
        "df_match": df_match,
        "df_gd": df_gd,
        "df_perf": df_perf
    }

if __name__ == "__main__":
    run_full_evaluation()
