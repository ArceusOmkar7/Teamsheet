"""
experiments/run_phase5a.py
==========================
Phase 5A: Fast Wins (No New Features, Training Changes Only)

Systematic Benchmark of:
  1. Class-Weighted Loss (MatchMLP, LightGBM, Logistic Regression, XGBoost)
     Sweeping draw weight w_D in [1.0, 1.2, 1.39, 1.5, 1.8, 2.2]
  2. Post-Processing Decision Threshold Scaling (alpha in [1.0 ... 2.5])
  3. Multi-Task Loss Weight Balancing (w_gd in [0.0, 0.1, 0.25, 0.5, 1.0])

Strict Temporal Discipline:
  - All searches evaluated on Walk-Forward Validation (Fold 1, Fold 2, Fold 3)
  - And Season 2023/24 Validation Set (Fold 3 val: 380 matches)
  - ZERO holdout evaluation (2024/25 test set is quarantined).
"""

import sys
import json
import time
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

from src.utils.config import PROCESSED_DIR
from src.models.splits import (
    load_match_splits,
    get_match_walk_forward_splits,
    PRE_LINEUP_MATCH_FEATURES,
    CONFIRMED_LINEUP_MATCH_FEATURES
)
from src.models.metrics import evaluate_match_classification, evaluate_regression
from src.models.neural_net import MatchDataset, MatchMLP
from src.models.train_nn_kfold import train_match_epoch, eval_match

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def set_seed(seed=42):
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def evaluate_threshold_tuning(probs: np.ndarray, y_true: np.ndarray, alpha_range=None) -> List[Dict[str, Any]]:
    """
    Evaluates decision threshold scaling on predicted probabilities:
      y_pred = argmax([P_H, alpha * P_D, P_A])
    Preserves underlying calibrated probabilities while adjusting decision boundary.
    """
    if alpha_range is None:
        alpha_range = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 2.0, 2.2, 2.5]
        
    results = []
    for alpha in alpha_range:
        scaled_probs = probs.copy()
        scaled_probs[:, 1] = scaled_probs[:, 1] * alpha
        y_pred = np.argmax(scaled_probs, axis=1)
        
        # Calculate classification metrics with scaled decision
        m = evaluate_match_classification(y_true, probs) # keeps original prob for log_loss/brier
        # override hard prediction metrics with scaled predictions
        from sklearn.metrics import accuracy_score, f1_score
        acc = float(round(accuracy_score(y_true, y_pred) * 100.0, 2))
        macro_f1 = float(round(f1_score(y_true, y_pred, average="macro", zero_division=0) * 100.0, 2))
        per_f1 = f1_score(y_true, y_pred, average=None, zero_division=0) * 100.0
        
        draw_true_mask = (y_true == 1)
        draw_pred_mask = (y_pred == 1)
        draw_rec = float(round(np.sum(draw_true_mask & draw_pred_mask) / max(1, np.sum(draw_true_mask)) * 100.0, 2))
        draw_prec = float(round(np.sum(draw_true_mask & draw_pred_mask) / max(1, np.sum(draw_pred_mask)) * 100.0, 2)) if np.sum(draw_pred_mask) > 0 else 0.0
        draw_count = int(np.sum(draw_pred_mask))

        results.append({
            "alpha": alpha,
            "accuracy_pct": acc,
            "macro_f1_pct": macro_f1,
            "home_f1_pct": round(float(per_f1[0]), 2),
            "draw_f1_pct": round(float(per_f1[1]), 2),
            "away_f1_pct": round(float(per_f1[2]), 2),
            "draw_recall_pct": draw_rec,
            "draw_precision_pct": draw_prec,
            "draws_predicted": draw_count,
            "log_loss": m["log_loss"],
            "brier_score": m["brier_score"]
        })
    return results

# ==============================================================================
# EXPERIMENT 1: CLASS-WEIGHTED LOSS SWEEP
# ==============================================================================
def run_experiment_5a1_class_weights(mf_df):
    print("\n" + "="*80)
    print(" EXPERIMENT 5A-1: CLASS-WEIGHTED LOSS & DRAW WEIGHT TUNING ")
    print("="*80)
    
    # 1. Classical ML Class Weighting (Walk-Forward Folds + Season 2023/24 Val)
    weights_sweep = [
        {"name": "Unweighted (w_D=1.0)", "w": [1.0, 1.0, 1.0]},
        {"name": "Inverse Freq (w_D=1.39)", "w": [0.77, 1.39, 1.01]},
        {"name": "Emphasis 1.2 (w_D=1.20)", "w": [0.77, 1.20, 1.00]},
        {"name": "Emphasis 1.5 (w_D=1.50)", "w": [0.77, 1.50, 1.00]},
        {"name": "Emphasis 1.8 (w_D=1.80)", "w": [0.77, 1.80, 1.00]},
        {"name": "Emphasis 2.2 (w_D=2.20)", "w": [0.77, 2.20, 1.00]},
    ]
    
    results = {
        "match_mlp": [],
        "lightgbm": [],
        "logistic_regression": [],
        "xgboost": []
    }
    
    features = PRE_LINEUP_MATCH_FEATURES
    
    # --- A. LightGBM & Logistic Regression & XGBoost ---
    print("\n>>> 1. Benchmarking Classical Models across Walk-Forward Folds...")
    
    for w_cfg in weights_sweep:
        w_vals = w_cfg["w"]
        w_dict = {0: w_vals[0], 1: w_vals[1], 2: w_vals[2]}
        
        # We will collect fold metrics
        lgb_fold_metrics = []
        lr_fold_metrics = []
        xgb_fold_metrics = []
        
        for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(mf_df, feature_mode="pre_lineup"):
            X_tr = mf_df.loc[tr_idx, features].values
            X_va = mf_df.loc[va_idx, features].values
            y_tr = mf_df.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_va = mf_df.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            
            # Sample weights
            sample_w_tr = np.array([w_dict[y] for y in y_tr])
            
            # LightGBM
            lgb = LGBMClassifier(
                n_estimators=100, learning_rate=0.03, max_depth=4,
                num_leaves=15, subsample=0.8, colsample_bytree=0.8,
                random_state=42, verbosity=-1
            )
            lgb.fit(X_tr, y_tr, sample_weight=sample_w_tr)
            lgb_probs = lgb.predict_proba(X_va)
            lgb_m = evaluate_match_classification(y_va, lgb_probs)
            lgb_fold_metrics.append(lgb_m)
            
            # Logistic Regression
            scaler = StandardScaler()
            X_tr_sc = scaler.fit_transform(X_tr)
            X_va_sc = scaler.transform(X_va)
            lr = LogisticRegression(max_iter=1000, C=0.5, class_weight=w_dict, random_state=42)
            lr.fit(X_tr_sc, y_tr)
            lr_probs = lr.predict_proba(X_va_sc)
            lr_m = evaluate_match_classification(y_va, lr_probs)
            lr_fold_metrics.append(lr_m)
            
            # XGBoost
            xgb = XGBClassifier(
                n_estimators=100, learning_rate=0.03, max_depth=3,
                subsample=0.8, colsample_bytree=0.8,
                random_state=42, verbosity=0
            )
            xgb.fit(X_tr, y_tr, sample_weight=sample_w_tr)
            xgb_probs = xgb.predict_proba(X_va)
            xgb_m = evaluate_match_classification(y_va, xgb_probs)
            xgb_fold_metrics.append(xgb_m)
            
        def agg_metrics(m_list):
            return {
                "log_loss": round(float(np.mean([m["log_loss"] for m in m_list])), 4),
                "brier_score": round(float(np.mean([m["brier_score"] for m in m_list])), 4),
                "accuracy_pct": round(float(np.mean([m["accuracy_pct"] for m in m_list])), 2),
                "macro_f1_pct": round(float(np.mean([m["macro_f1_pct"] for m in m_list])), 2),
                "home_f1_pct": round(float(np.mean([m["home_f1_pct"] for m in m_list])), 2),
                "draw_f1_pct": round(float(np.mean([m["draw_f1_pct"] for m in m_list])), 2),
                "away_f1_pct": round(float(np.mean([m["away_f1_pct"] for m in m_list])), 2),
                "draw_recall_pct": round(float(np.mean([m["draw_recall_pct"] for m in m_list])), 2),
                "draw_precision_pct": round(float(np.mean([m["draw_precision_pct"] for m in m_list])), 2),
            }
            
        lgb_agg = agg_metrics(lgb_fold_metrics)
        lr_agg = agg_metrics(lr_fold_metrics)
        xgb_agg = agg_metrics(xgb_fold_metrics)
        
        results["lightgbm"].append({"config": w_cfg["name"], "weights": w_vals, **lgb_agg})
        results["logistic_regression"].append({"config": w_cfg["name"], "weights": w_vals, **lr_agg})
        results["xgboost"].append({"config": w_cfg["name"], "weights": w_vals, **xgb_agg})
        
        print(f"  [LGBM] {w_cfg['name']:<26} -> Acc: {lgb_agg['accuracy_pct']:5.2f}% | Macro F1: {lgb_agg['macro_f1_pct']:5.2f}% | Draw Recall: {lgb_agg['draw_recall_pct']:5.2f}% | Draw F1: {lgb_agg['draw_f1_pct']:5.2f}% | LogLoss: {lgb_agg['log_loss']}")
        print(f"  [LR]   {w_cfg['name']:<26} -> Acc: {lr_agg['accuracy_pct']:5.2f}% | Macro F1: {lr_agg['macro_f1_pct']:5.2f}% | Draw Recall: {lr_agg['draw_recall_pct']:5.2f}% | Draw F1: {lr_agg['draw_f1_pct']:5.2f}% | LogLoss: {lr_agg['log_loss']}")
        print(f"  [XGB]  {w_cfg['name']:<26} -> Acc: {xgb_agg['accuracy_pct']:5.2f}% | Macro F1: {xgb_agg['macro_f1_pct']:5.2f}% | Draw Recall: {xgb_agg['draw_recall_pct']:5.2f}% | Draw F1: {xgb_agg['draw_f1_pct']:5.2f}% | LogLoss: {xgb_agg['log_loss']}")

    # --- B. MatchMLP (PyTorch) ---
    print("\n>>> 2. Benchmarking MatchMLP across Walk-Forward Folds...")
    nn_cfg = {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4}
    
    for w_cfg in weights_sweep:
        w_vals = w_cfg["w"]
        weights_t = torch.tensor(w_vals, dtype=torch.float32).to(DEVICE)
        criterion_ce = nn.CrossEntropyLoss(weight=weights_t)
        criterion_huber = nn.HuberLoss(delta=1.0)
        
        nn_fold_metrics = []
        set_seed(42)
        
        for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(mf_df, feature_mode="pre_lineup"):
            X_tr_raw = mf_df.loc[tr_idx, features].values
            X_va_raw = mf_df.loc[va_idx, features].values
            y_res_tr = mf_df.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_tr = mf_df.loc[tr_idx, "goal_difference_label"].values
            y_res_va = mf_df.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_va = mf_df.loc[va_idx, "goal_difference_label"].values
            
            scaler = StandardScaler()
            X_tr = scaler.fit_transform(X_tr_raw)
            X_va = scaler.transform(X_va_raw)
            
            train_ds = MatchDataset(X_tr, y_res_tr, y_gd_tr)
            train_loader = DataLoader(train_ds, batch_size=32, shuffle=True)
            
            model = MatchMLP(
                input_dim=len(features),
                hidden_dims=nn_cfg["hidden_dims"],
                activation=nn_cfg["activation"],
                norm_type=nn_cfg["norm_type"],
                dropout=nn_cfg["dropout"]
            ).to(DEVICE)
            
            optimizer = optim.AdamW(model.parameters(), lr=nn_cfg["lr"], weight_decay=nn_cfg["weight_decay"])
            scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=40)
            
            for epoch in range(40):
                train_match_epoch(model, train_loader, optimizer, criterion_ce, criterion_huber, scheduler, w_gd=0.25)
                
            m_cls, _, _, _ = eval_match(model, X_va, y_res_va, y_gd_va)
            nn_fold_metrics.append(m_cls)
            
        nn_agg = agg_metrics(nn_fold_metrics)
        results["match_mlp"].append({"config": w_cfg["name"], "weights": w_vals, **nn_agg})
        print(f"  [MLP]  {w_cfg['name']:<26} -> Acc: {nn_agg['accuracy_pct']:5.2f}% | Macro F1: {nn_agg['macro_f1_pct']:5.2f}% | Draw Recall: {nn_agg['draw_recall_pct']:5.2f}% | Draw F1: {nn_agg['draw_f1_pct']:5.2f}% | LogLoss: {nn_agg['log_loss']}")

    return results

# ==============================================================================
# EXPERIMENT 2: POST-PROCESSING DECISION THRESHOLD TUNING (TASK 5A-2)
# ==============================================================================
def run_experiment_5a2_threshold_tuning(mf_df):
    print("\n" + "="*80)
    print(" EXPERIMENT 5A-2: DECISION THRESHOLD TUNING & REBALANCING ")
    print("="*80)
    
    # We test threshold scaling on 2023/24 validation set (Fold 3 val, 380 matches)
    # using unweighted models to see if threshold post-processing beats loss weighting.
    features = PRE_LINEUP_MATCH_FEATURES
    
    # Get Fold 3 (Train 20-23, Val 23/24)
    fold3_tr_mask = mf_df["season"].isin(["2020-2021", "2021-2022", "2022-2023"])
    fold3_va_mask = mf_df["season"] == "2023-2024"
    
    X_tr = mf_df.loc[fold3_tr_mask, features].values
    y_tr = mf_df.loc[fold3_tr_mask, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
    y_gd_tr = mf_df.loc[fold3_tr_mask, "goal_difference_label"].values
    
    X_va = mf_df.loc[fold3_va_mask, features].values
    y_va = mf_df.loc[fold3_va_mask, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
    y_gd_va = mf_df.loc[fold3_va_mask, "goal_difference_label"].values
    
    scaler = StandardScaler()
    X_tr_sc = scaler.fit_transform(X_tr)
    X_va_sc = scaler.transform(X_va)
    
    # 1. Train Unweighted LightGBM
    lgb = LGBMClassifier(n_estimators=100, learning_rate=0.03, max_depth=4, num_leaves=15, subsample=0.8, colsample_bytree=0.8, random_state=42, verbosity=-1)
    lgb.fit(X_tr, y_tr)
    lgb_probs = lgb.predict_proba(X_va)
    
    # 2. Train Unweighted MatchMLP
    set_seed(42)
    train_ds = MatchDataset(X_tr_sc, y_tr, y_gd_tr)
    loader = DataLoader(train_ds, batch_size=32, shuffle=True)
    mlp = MatchMLP(input_dim=len(features), hidden_dims=[128, 64, 32], activation="gelu", norm_type="batchnorm", dropout=0.2).to(DEVICE)
    opt = optim.AdamW(mlp.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=40)
    for epoch in range(40):
        train_match_epoch(mlp, loader, opt, nn.CrossEntropyLoss(), nn.HuberLoss(), sched, w_gd=0.25)
    mlp.eval()
    with torch.no_grad():
        mlp_logits, _ = mlp(torch.tensor(X_va_sc, dtype=torch.float32).to(DEVICE))
        mlp_probs = torch.softmax(mlp_logits, dim=-1).cpu().numpy()
        
    # 3. Train Unweighted Logistic Regression
    lr = LogisticRegression(max_iter=1000, C=0.5, random_state=42)
    lr.fit(X_tr_sc, y_tr)
    lr_probs = lr.predict_proba(X_va_sc)
    
    alpha_range = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 2.0, 2.2, 2.5]
    
    results = {
        "lightgbm": evaluate_threshold_tuning(lgb_probs, y_va, alpha_range),
        "match_mlp": evaluate_threshold_tuning(mlp_probs, y_va, alpha_range),
        "logistic_regression": evaluate_threshold_tuning(lr_probs, y_va, alpha_range)
    }
    
    print("\n>>> LightGBM Decision Threshold Sweep on 2023/24 Val (N=380):")
    print(f"  {'alpha':<6} | {'Accuracy':<9} | {'Macro F1':<9} | {'Draw Recall':<12} | {'Draw Prec':<10} | {'Draw F1':<8} | {'Draws Pred':<10}")
    print("  " + "-"*75)
    for row in results["lightgbm"]:
        print(f"  {row['alpha']:<6.2f} | {row['accuracy_pct']:5.2f}%   | {row['macro_f1_pct']:5.2f}%   | {row['draw_recall_pct']:6.2f}%     | {row['draw_precision_pct']:6.2f}%   | {row['draw_f1_pct']:5.2f}%  | {row['draws_predicted']:<10d}")
        
    print("\n>>> MatchMLP Decision Threshold Sweep on 2023/24 Val (N=380):")
    print(f"  {'alpha':<6} | {'Accuracy':<9} | {'Macro F1':<9} | {'Draw Recall':<12} | {'Draw Prec':<10} | {'Draw F1':<8} | {'Draws Pred':<10}")
    print("  " + "-"*75)
    for row in results["match_mlp"]:
        print(f"  {row['alpha']:<6.2f} | {row['accuracy_pct']:5.2f}%   | {row['macro_f1_pct']:5.2f}%   | {row['draw_recall_pct']:6.2f}%     | {row['draw_precision_pct']:6.2f}%   | {row['draw_f1_pct']:5.2f}%  | {row['draws_predicted']:<10d}")

    return results

# ==============================================================================
# EXPERIMENT 3: MULTI-TASK LOSS BALANCING (TASK 5A-3)
# ==============================================================================
def run_experiment_5a3_multitask_loss(mf_df):
    print("\n" + "="*80)
    print(" EXPERIMENT 5A-3: MULTI-TASK LOSS BALANCING (w_gd SWEEP) ")
    print("="*80)
    
    features = PRE_LINEUP_MATCH_FEATURES
    nn_cfg = {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4}
    
    w_gd_values = [0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0]
    results = []
    
    criterion_ce = nn.CrossEntropyLoss()
    criterion_huber = nn.HuberLoss(delta=1.0)
    
    for w_gd in w_gd_values:
        set_seed(42)
        fold_cls_metrics = []
        fold_reg_metrics = []
        
        for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(mf_df, feature_mode="pre_lineup"):
            X_tr_raw = mf_df.loc[tr_idx, features].values
            X_va_raw = mf_df.loc[va_idx, features].values
            y_res_tr = mf_df.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_tr = mf_df.loc[tr_idx, "goal_difference_label"].values
            y_res_va = mf_df.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_va = mf_df.loc[va_idx, "goal_difference_label"].values
            
            scaler = StandardScaler()
            X_tr = scaler.fit_transform(X_tr_raw)
            X_va = scaler.transform(X_va_raw)
            
            train_ds = MatchDataset(X_tr, y_res_tr, y_gd_tr)
            train_loader = DataLoader(train_ds, batch_size=32, shuffle=True)
            
            model = MatchMLP(
                input_dim=len(features),
                hidden_dims=nn_cfg["hidden_dims"],
                activation=nn_cfg["activation"],
                norm_type=nn_cfg["norm_type"],
                dropout=nn_cfg["dropout"]
            ).to(DEVICE)
            
            optimizer = optim.AdamW(model.parameters(), lr=nn_cfg["lr"], weight_decay=nn_cfg["weight_decay"])
            scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=40)
            
            for epoch in range(40):
                train_match_epoch(model, train_loader, optimizer, criterion_ce, criterion_huber, scheduler, w_gd=w_gd)
                
            m_cls, m_reg, _, _ = eval_match(model, X_va, y_res_va, y_gd_va)
            fold_cls_metrics.append(m_cls)
            fold_reg_metrics.append(m_reg)
            
        mean_ll = round(float(np.mean([m["log_loss"] for m in fold_cls_metrics])), 4)
        mean_br = round(float(np.mean([m["brier_score"] for m in fold_cls_metrics])), 4)
        mean_acc = round(float(np.mean([m["accuracy_pct"] for m in fold_cls_metrics])), 2)
        mean_f1 = round(float(np.mean([m["macro_f1_pct"] for m in fold_cls_metrics])), 2)
        mean_mae = round(float(np.mean([m["mae"] for m in fold_reg_metrics])), 3)
        mean_rmse = round(float(np.mean([m["rmse"] for m in fold_reg_metrics])), 3)
        mean_r = round(float(np.mean([m["pearson_r"] for m in fold_reg_metrics])), 3)
        
        row = {
            "w_gd": w_gd,
            "wf_log_loss": mean_ll,
            "wf_brier": mean_br,
            "wf_accuracy_pct": mean_acc,
            "wf_macro_f1_pct": mean_f1,
            "gd_mae": mean_mae,
            "gd_rmse": mean_rmse,
            "gd_pearson_r": mean_r
        }
        results.append(row)
        print(f"  w_gd = {w_gd:<4} -> WF LogLoss: {mean_ll:.4f} | Brier: {mean_br:.4f} | Acc: {mean_acc:5.2f}% | Macro F1: {mean_f1:5.2f}% | GD MAE: {mean_mae:.3f} | Pearson r: {mean_r:.3f}")
        
    return results

def main():
    t_start = time.time()
    print("="*80)
    print("       STARTING PHASE 5A: FAST WINS EXPERIMENTAL BENCHMARK       ")
    print("="*80)
    print(f"PyTorch Device: {DEVICE}")
    
    mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    print(f"Loaded match_features.csv: {mf_df.shape[0]} matches across {mf_df['season'].nunique()} seasons.")
    
    res_5a1 = run_experiment_5a1_class_weights(mf_df)
    res_5a2 = run_experiment_5a2_threshold_tuning(mf_df)
    res_5a3 = run_experiment_5a3_multitask_loss(mf_df)
    
    all_results = {
        "meta": {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_runtime_seconds": round(time.time() - t_start, 1),
            "device": str(DEVICE),
            "seasons": sorted(mf_df["season"].unique().tolist()),
            "val_season": "2023-2024",
            "holdout_test_season_quarantined": "2024-2025"
        },
        "experiment_5a1_class_weights": res_5a1,
        "experiment_5a2_threshold_tuning": res_5a2,
        "experiment_5a3_multitask_loss": res_5a3
    }
    
    out_file = Path("experiments/phase5a_results.json")
    with open(out_file, "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n[OK] Complete Phase 5A results saved to {out_file.resolve()} in {all_results['meta']['total_runtime_seconds']}s")

if __name__ == "__main__":
    main()
