"""
experiments/run_phase5d.py
==========================
Phase 5D: Ensembling, Stacking, Two-Stage Conditioning & Final 2024/25 Holdout Evaluation

Implements:
  1. Level-1 Stacking Meta-Learner (5D-1):
     - Level-0 models: CatBoost, XGBoost (Optuna-tuned), LightGBM (Optuna-tuned), MatchOrdinalNet
     - Meta-learners: Simple Average Blend, Optimal Simplex-Weighted Blend (LogLoss minimization),
       L2-Regularized Multi-Class Logistic Regression Stacker, Non-Negative Ridge Stacker.
  2. Two-Stage Conditioning for Goal Difference (5D-2):
     - Conditions continuous Goal Difference prediction on stage-1 predicted outcome probabilities
       [P_H, P_D, P_A, P_H - P_A].
     - Evaluates Ridge Regressor and LightGBM Regressor with vs without stage-1 conditioning.
  3. Final 2024/25 Holdout Evaluation & Artifact Persistence (5D-3):
     - Trains winning models on all 1,520 development matches (2020/21 – 2023/24).
     - Evaluates uncalibrated and calibrated predictions on the 380-match 2024/25 holdout test set.
     - Benchmarks against Bet365 Market Implied Odds and Phase 4 baselines.
     - Persists production checkpoints and metadata into models/.
"""

import sys
import json
import time
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Tuple
from scipy.optimize import minimize

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression, Ridge
from lightgbm import LGBMClassifier, LGBMRegressor
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from src.utils.config import PROCESSED_DIR, MODELS_DIR
from src.models.splits import (
    get_match_walk_forward_splits,
    load_match_splits,
    PRE_LINEUP_MATCH_FEATURES
)
from src.models.metrics import evaluate_match_classification, evaluate_regression
from src.models.calibration import compute_ece, TemperatureScaler
from experiments.run_phase5b import compute_phase5b_candidate_features, prune_collinear_features
from experiments.run_phase5c import MatchOrdinalNet, map_gd_to_7class

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def set_seed(seed=42):
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def evaluate_with_threshold(probs: np.ndarray, y_true: np.ndarray, alpha: float = 1.70) -> Dict[str, float]:
    m = evaluate_match_classification(y_true, probs)
    scaled = probs.copy()
    scaled[:, 1] *= alpha
    y_pred = np.argmax(scaled, axis=1)
    
    from sklearn.metrics import accuracy_score, f1_score
    acc = float(round(accuracy_score(y_true, y_pred) * 100.0, 2))
    macro_f1 = float(round(f1_score(y_true, y_pred, average="macro", zero_division=0) * 100.0, 2))
    draw_rec = float(round(np.sum((y_true == 1) & (y_pred == 1)) / max(1, np.sum(y_true == 1)) * 100.0, 2))
    draw_prec = float(round(np.sum((y_true == 1) & (y_pred == 1)) / max(1, np.sum(y_pred == 1)) * 100.0, 2)) if np.sum(y_pred == 1) > 0 else 0.0
    
    ece, _, _, _ = compute_ece(y_true, probs, n_bins=10)
    
    return {
        "log_loss": m["log_loss"],
        "brier_score": m["brier_score"],
        "ece": round(float(ece), 4),
        "acc_std": m["accuracy_pct"],
        "macro_f1_std": m["macro_f1_pct"],
        "acc_thresholded": acc,
        "macro_f1_thresholded": macro_f1,
        "draw_recall_thresholded": draw_rec,
        "draw_precision_thresholded": draw_prec
    }

class OrdinalDataset(Dataset):
    def __init__(self, X, y_1x2, y_margin):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y_1x2 = torch.tensor(y_1x2, dtype=torch.long)
        self.y_margin = torch.tensor(y_margin, dtype=torch.long)
    def __len__(self): return len(self.X)
    def __getitem__(self, idx): return self.X[idx], self.y_1x2[idx], self.y_margin[idx]

def train_ordinal_net(X_tr: np.ndarray, y_res_tr: np.ndarray, y_gd_tr: np.ndarray, epochs: int = 40) -> MatchOrdinalNet:
    set_seed(42)
    y_mar_tr = map_gd_to_7class(y_gd_tr)
    ds = OrdinalDataset(X_tr, y_res_tr, y_mar_tr)
    loader = DataLoader(ds, batch_size=32, shuffle=True)
    
    model = MatchOrdinalNet(input_dim=X_tr.shape[1], hidden_dim=64, dropout=0.25).to(DEVICE)
    opt = optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    criterion_ce = nn.CrossEntropyLoss()
    
    model.train()
    for epoch in range(epochs):
        for X_b, y_1x2_b, y_mar_b in loader:
            X_b, y_1x2_b, y_mar_b = X_b.to(DEVICE), y_1x2_b.to(DEVICE), y_mar_b.to(DEVICE)
            opt.zero_grad()
            l_1x2, l_mar = model(X_b)
            loss = criterion_ce(l_1x2, y_1x2_b) + 0.25 * criterion_ce(l_mar, y_mar_b)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            opt.step()
        sched.step()
    return model

def predict_ordinal_net(model: MatchOrdinalNet, X: np.ndarray) -> np.ndarray:
    model.eval()
    with torch.no_grad():
        logits, _ = model(torch.tensor(X, dtype=torch.float32).to(DEVICE))
        probs = torch.softmax(logits, dim=-1).cpu().numpy()
    return probs

def optimize_simplex_weights(prob_list: List[np.ndarray], y_true: np.ndarray) -> np.ndarray:
    """
    Finds convex weights w_m >= 0, sum(w_m) = 1 that minimize multi-class LogLoss.
    """
    n_models = len(prob_list)
    
    def loss_func(weights):
        # normalize weights to simplex
        w = np.maximum(0, weights)
        if np.sum(w) == 0:
            return 999.0
        w = w / np.sum(w)
        blended = np.zeros_like(prob_list[0])
        for i in range(n_models):
            blended += w[i] * prob_list[i]
        blended = np.clip(blended, 1e-15, 1.0 - 1e-15)
        # multi-class logloss
        y_onehot = np.eye(3)[y_true]
        return -np.mean(np.sum(y_onehot * np.log(blended), axis=1))

    init_w = np.ones(n_models) / n_models
    bounds = [(0.0, 1.0) for _ in range(n_models)]
    constraints = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0})
    
    res = minimize(loss_func, init_w, method='SLSQP', bounds=bounds, constraints=constraints)
    best_w = np.maximum(0, res.x)
    best_w = best_w / np.sum(best_w)
    return best_w

# ==============================================================================
# MAIN RUNNER
# ==============================================================================
def run_phase5d():
    print("=" * 80)
    print("      PHASE 5D: ENSEMBLING, STACKING, CONDITIONING & HOLDOUT EVALUATION     ")
    print("=" * 80)
    
    # 1. Feature Engineering & Dataset Assembly
    cand_df = compute_phase5b_candidate_features()
    mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    retained_cols, _ = prune_collinear_features(cand_df, mf_df, threshold=0.85)
    merged = pd.merge(mf_df, cand_df, on="match_id")
    
    feature_cols = PRE_LINEUP_MATCH_FEATURES + retained_cols
    print(f"\nFinal feature set: {len(feature_cols)} features (52 baseline + {len(retained_cols)} 5B signals)")
    
    # Optuna-tuned hyperparameters from Phase 5C
    lgb_params = {
        'learning_rate': 0.0408,
        'num_leaves': 8,
        'max_depth': 2,
        'colsample_bytree': 0.68,
        'subsample': 0.72,
        'reg_alpha': 3.938,
        'reg_lambda': 5.379,
        'min_child_samples': 23,
        'n_estimators': 100,
        'random_state': 42,
        'verbosity': -1
    }
    
    xgb_params = {
        'learning_rate': 0.0317,
        'max_depth': 2,
        'colsample_bytree': 0.59,
        'subsample': 0.77,
        'reg_alpha': 2.890,
        'reg_lambda': 4.621,
        'n_estimators': 100,
        'random_state': 42,
        'verbosity': 0
    }
    
    results = {
        "walk_forward_level0": {},
        "walk_forward_stacking": {},
        "two_stage_goal_diff": {},
        "holdout_evaluation": {}
    }

    # ==========================================================================
    # TASK 5D-1: WALK-FORWARD EVALUATION OF LEVEL-0 & LEVEL-1 STACKERS
    # ==========================================================================
    print("\n" + "=" * 80)
    print(" TASK 5D-1: WALK-FORWARD CROSS-VALIDATION & LEVEL-1 META-LEARNERS ")
    print("=" * 80)
    
    # Track out-of-fold predictions for each validation season
    # Models: CatBoost (0), XGBoost (1), LightGBM (2), OrdinalNet (3), LogisticReg (4)
    model_names = ["CatBoost", "XGBoost", "LightGBM", "MatchOrdinalNet", "LogisticRegression"]
    
    oof_preds = {name: [] for name in model_names}
    oof_y_true = []
    
    # Per-fold storage for evaluating each model independently
    fold_metrics = {name: [] for name in model_names}
    
    # Per-fold ensembling storage
    fold_simple_blend_metrics = []
    fold_weighted_blend_metrics = []
    fold_logreg_stack_metrics = []
    fold_weights_list = []

    for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        print(f"\n--- Walk-Forward Fold {fold}: Train {tr_seas} ({len(tr_idx)}) -> Val {va_seas} ({len(va_idx)}) ---")
        X_tr_raw = merged.loc[tr_idx, feature_cols].values
        X_va_raw = merged.loc[va_idx, feature_cols].values
        y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_gd_tr = merged.loc[tr_idx, "goal_difference_label"].values
        
        # Scaling for neural net and logistic regression
        scaler = StandardScaler()
        X_tr_scaled = scaler.fit_transform(X_tr_raw)
        X_va_scaled = scaler.transform(X_va_raw)
        
        # 1. CatBoost
        cb = CatBoostClassifier(iterations=150, learning_rate=0.03, depth=4, l2_leaf_reg=5.0,
                                loss_function="MultiClass", random_seed=42, verbose=0)
        cb.fit(X_tr_raw, y_tr)
        p_cb = cb.predict_proba(X_va_raw)
        
        # 2. XGBoost
        xgb = XGBClassifier(**xgb_params)
        xgb.fit(X_tr_raw, y_tr)
        p_xgb = xgb.predict_proba(X_va_raw)
        
        # 3. LightGBM
        lgb = LGBMClassifier(**lgb_params)
        lgb.fit(X_tr_raw, y_tr)
        p_lgb = lgb.predict_proba(X_va_raw)
        
        # 4. MatchOrdinalNet
        ord_net = train_ordinal_net(X_tr_scaled, y_tr, y_gd_tr, epochs=40)
        p_ord = predict_ordinal_net(ord_net, X_va_scaled)
        
        # 5. Logistic Regression Baseline
        lr = LogisticRegression(C=0.1, max_iter=500, random_state=42)
        lr.fit(X_tr_scaled, y_tr)
        p_lr = lr.predict_proba(X_va_scaled)
        
        probs_dict = {
            "CatBoost": p_cb,
            "XGBoost": p_xgb,
            "LightGBM": p_lgb,
            "MatchOrdinalNet": p_ord,
            "LogisticRegression": p_lr
        }
        
        for name in model_names:
            m = evaluate_with_threshold(probs_dict[name], y_va, alpha=1.70)
            fold_metrics[name].append(m)
            oof_preds[name].append(probs_dict[name])
            
        oof_y_true.append(y_va)
        
        # --- LEVEL-1 ENSEMBLES ON VALIDATION FOLD ---
        # A. Simple Equal Blend (Top 4 models: CB, XGB, LGB, OrdNet)
        top4_probs = [p_cb, p_xgb, p_lgb, p_ord]
        p_simple = np.mean(top4_probs, axis=0)
        m_simple = evaluate_with_threshold(p_simple, y_va, alpha=1.70)
        fold_simple_blend_metrics.append(m_simple)
        
        # B. Optimized Simplex Blend
        # To avoid validation leakage, train simplex weights on internal train fold predictions
        # Generate internal train fold predictions via 3-fold inner split
        inner_kf_indices = np.array_split(np.random.RandomState(42).permutation(len(X_tr_raw)), 3)
        inner_cb_oof = np.zeros_like(cb.predict_proba(X_tr_raw))
        inner_xgb_oof = np.zeros_like(inner_cb_oof)
        inner_lgb_oof = np.zeros_like(inner_cb_oof)
        inner_ord_oof = np.zeros_like(inner_cb_oof)
        
        for ik in range(3):
            val_in_idx = inner_kf_indices[ik]
            tr_in_idx = np.setdiff1d(np.arange(len(X_tr_raw)), val_in_idx)
            
            # fit inner models
            cb_in = CatBoostClassifier(iterations=120, learning_rate=0.03, depth=4, l2_leaf_reg=5.0,
                                       loss_function="MultiClass", random_seed=42, verbose=0)
            cb_in.fit(X_tr_raw[tr_in_idx], y_tr[tr_in_idx])
            inner_cb_oof[val_in_idx] = cb_in.predict_proba(X_tr_raw[val_in_idx])
            
            xgb_in = XGBClassifier(**xgb_params)
            xgb_in.fit(X_tr_raw[tr_in_idx], y_tr[tr_in_idx])
            inner_xgb_oof[val_in_idx] = xgb_in.predict_proba(X_tr_raw[val_in_idx])
            
            lgb_in = LGBMClassifier(**lgb_params)
            lgb_in.fit(X_tr_raw[tr_in_idx], y_tr[tr_in_idx])
            inner_lgb_oof[val_in_idx] = lgb_in.predict_proba(X_tr_raw[val_in_idx])
            
            sc_in = StandardScaler()
            X_tr_in_sc = sc_in.fit_transform(X_tr_raw[tr_in_idx])
            X_val_in_sc = sc_in.transform(X_tr_raw[val_in_idx])
            ord_in = train_ordinal_net(X_tr_in_sc, y_tr[tr_in_idx], y_gd_tr[tr_in_idx], epochs=35)
            inner_ord_oof[val_in_idx] = predict_ordinal_net(ord_in, X_val_in_sc)
            
        inner_list = [inner_cb_oof, inner_xgb_oof, inner_lgb_oof, inner_ord_oof]
        opt_w = optimize_simplex_weights(inner_list, y_tr)
        fold_weights_list.append(opt_w)
        
        p_weighted = np.zeros_like(p_cb)
        for i, w in enumerate(opt_w):
            p_weighted += w * top4_probs[i]
            
        m_weighted = evaluate_with_threshold(p_weighted, y_va, alpha=1.70)
        fold_weighted_blend_metrics.append(m_weighted)
        
        # C. Regularized Logistic Regression Stacker
        # Stack feature vector: [p_cb, p_xgb, p_lgb, p_ord] -> 12 dimensions
        Z_tr = np.hstack([inner_cb_oof, inner_xgb_oof, inner_lgb_oof, inner_ord_oof])
        Z_va = np.hstack([p_cb, p_xgb, p_lgb, p_ord])
        
        meta_lr = LogisticRegression(C=0.1, max_iter=300, random_state=42)
        meta_lr.fit(Z_tr, y_tr)
        p_stack = meta_lr.predict_proba(Z_va)
        m_stack = evaluate_with_threshold(p_stack, y_va, alpha=1.70)
        fold_logreg_stack_metrics.append(m_stack)
        
        print(f"  Fold {fold} Results:")
        print(f"    CatBoost    : LogLoss={m['log_loss']:.4f}")
        print(f"    Simple Blend: LogLoss={m_simple['log_loss']:.4f} | Acc(Thresh)={m_simple['acc_thresholded']:.2f}%")
        print(f"    Weight Blend: LogLoss={m_weighted['log_loss']:.4f} (Weights: CB={opt_w[0]:.2f}, XGB={opt_w[1]:.2f}, LGB={opt_w[2]:.2f}, OrdNet={opt_w[3]:.2f})")
        print(f"    LogReg Stack: LogLoss={m_stack['log_loss']:.4f} | Acc(Thresh)={m_stack['acc_thresholded']:.2f}%")

    # Aggregate Walk-Forward Level-0 results
    for name in model_names:
        results["walk_forward_level0"][name] = {
            "log_loss": round(float(np.mean([m["log_loss"] for m in fold_metrics[name]])), 4),
            "brier_score": round(float(np.mean([m["brier_score"] for m in fold_metrics[name]])), 4),
            "ece": round(float(np.mean([m["ece"] for m in fold_metrics[name]])), 4),
            "acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_metrics[name]])), 2),
            "macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_metrics[name]])), 2),
            "draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_metrics[name]])), 2),
            "draw_precision_thresholded": round(float(np.mean([m["draw_precision_thresholded"] for m in fold_metrics[name]])), 2)
        }

    # Aggregate Walk-Forward Stacking results
    mean_weights = np.mean(fold_weights_list, axis=0)
    results["walk_forward_stacking"]["simple_average_blend"] = {
        "log_loss": round(float(np.mean([m["log_loss"] for m in fold_simple_blend_metrics])), 4),
        "brier_score": round(float(np.mean([m["brier_score"] for m in fold_simple_blend_metrics])), 4),
        "ece": round(float(np.mean([m["ece"] for m in fold_simple_blend_metrics])), 4),
        "acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_simple_blend_metrics])), 2),
        "macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_simple_blend_metrics])), 2),
        "draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_simple_blend_metrics])), 2),
        "draw_precision_thresholded": round(float(np.mean([m["draw_precision_thresholded"] for m in fold_simple_blend_metrics])), 2)
    }
    
    results["walk_forward_stacking"]["optimal_simplex_blend"] = {
        "log_loss": round(float(np.mean([m["log_loss"] for m in fold_weighted_blend_metrics])), 4),
        "brier_score": round(float(np.mean([m["brier_score"] for m in fold_weighted_blend_metrics])), 4),
        "ece": round(float(np.mean([m["ece"] for m in fold_weighted_blend_metrics])), 4),
        "acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_weighted_blend_metrics])), 2),
        "macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_weighted_blend_metrics])), 2),
        "draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_weighted_blend_metrics])), 2),
        "draw_precision_thresholded": round(float(np.mean([m["draw_precision_thresholded"] for m in fold_weighted_blend_metrics])), 2),
        "mean_weights": {
            "CatBoost": round(float(mean_weights[0]), 3),
            "XGBoost": round(float(mean_weights[1]), 3),
            "LightGBM": round(float(mean_weights[2]), 3),
            "MatchOrdinalNet": round(float(mean_weights[3]), 3)
        }
    }
    
    results["walk_forward_stacking"]["logreg_stacker"] = {
        "log_loss": round(float(np.mean([m["log_loss"] for m in fold_logreg_stack_metrics])), 4),
        "brier_score": round(float(np.mean([m["brier_score"] for m in fold_logreg_stack_metrics])), 4),
        "ece": round(float(np.mean([m["ece"] for m in fold_logreg_stack_metrics])), 4),
        "acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_logreg_stack_metrics])), 2),
        "macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_logreg_stack_metrics])), 2),
        "draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_logreg_stack_metrics])), 2),
        "draw_precision_thresholded": round(float(np.mean([m["draw_precision_thresholded"] for m in fold_logreg_stack_metrics])), 2)
    }
    
    print("\n" + "=" * 80)
    print(" WALK-FORWARD LEVEL-1 STACKING SUMMARY ")
    print("=" * 80)
    for model_k, data in results["walk_forward_stacking"].items():
        print(f"  {model_k:25s} -> LogLoss: {data['log_loss']:.4f} | Brier: {data['brier_score']:.4f} | Acc(Thresh): {data['acc_thresholded']:.2f}% | Macro F1: {data['macro_f1_thresholded']:.2f}%")

    # ==========================================================================
    # TASK 5D-2: TWO-STAGE CONDITIONING FOR GOAL DIFFERENCE
    # ==========================================================================
    print("\n" + "=" * 80)
    print(" TASK 5D-2: TWO-STAGE CONDITIONING FOR GOAL DIFFERENCE REGRESSION ")
    print("=" * 80)
    
    # We compare:
    # Direct Regressor: Features X -> Goal Diff
    # Conditioned Regressor: Features X + [P_H, P_D, P_A, P_H - P_A] -> Goal Diff
    
    ridge_direct_metrics = []
    ridge_cond_metrics = []
    lgb_direct_metrics = []
    lgb_cond_metrics = []
    
    for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        X_tr_raw = merged.loc[tr_idx, feature_cols].values
        X_va_raw = merged.loc[va_idx, feature_cols].values
        y_gd_tr = merged.loc[tr_idx, "goal_difference_label"].values
        y_gd_va = merged.loc[va_idx, "goal_difference_label"].values
        y_res_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        
        # 1. Generate Stage 1 Probabilities (using CatBoost as reliable stage 1 predictor)
        cb_st1 = CatBoostClassifier(iterations=150, learning_rate=0.03, depth=4, l2_leaf_reg=5.0,
                                    loss_function="MultiClass", random_seed=42, verbose=0)
        cb_st1.fit(X_tr_raw, y_res_tr)
        p_tr = cb_st1.predict_proba(X_tr_raw)
        p_va = cb_st1.predict_proba(X_va_raw)
        
        # Additional probability engineered features: P_H - P_A (expected dominance)
        cond_tr = np.column_stack([p_tr, p_tr[:, 0] - p_tr[:, 2]])
        cond_va = np.column_stack([p_va, p_va[:, 0] - p_va[:, 2]])
        
        X_tr_cond = np.hstack([X_tr_raw, cond_tr])
        X_va_cond = np.hstack([X_va_raw, cond_va])
        
        # Scaled versions for Ridge
        sc_d = StandardScaler()
        X_tr_d_sc = sc_d.fit_transform(X_tr_raw)
        X_va_d_sc = sc_d.transform(X_va_raw)
        
        sc_c = StandardScaler()
        X_tr_c_sc = sc_c.fit_transform(X_tr_cond)
        X_va_c_sc = sc_c.transform(X_va_cond)
        
        # Direct Ridge
        r_d = Ridge(alpha=10.0)
        r_d.fit(X_tr_d_sc, y_gd_tr)
        pred_r_d = r_d.predict(X_va_d_sc)
        ridge_direct_metrics.append(evaluate_regression(y_gd_va, pred_r_d))
        
        # Conditioned Ridge
        r_c = Ridge(alpha=10.0)
        r_c.fit(X_tr_c_sc, y_gd_tr)
        pred_r_c = r_c.predict(X_va_c_sc)
        ridge_cond_metrics.append(evaluate_regression(y_gd_va, pred_r_c))
        
        # Direct LightGBM
        lgb_r_d = LGBMRegressor(n_estimators=100, max_depth=2, reg_alpha=2.0, reg_lambda=3.0,
                                learning_rate=0.03, random_state=42, verbosity=-1)
        lgb_r_d.fit(X_tr_raw, y_gd_tr)
        pred_lgb_d = lgb_r_d.predict(X_va_raw)
        lgb_direct_metrics.append(evaluate_regression(y_gd_va, pred_lgb_d))
        
        # Conditioned LightGBM
        lgb_r_c = LGBMRegressor(n_estimators=100, max_depth=2, reg_alpha=2.0, reg_lambda=3.0,
                                learning_rate=0.03, random_state=42, verbosity=-1)
        lgb_r_c.fit(X_tr_cond, y_gd_tr)
        pred_lgb_c = lgb_r_c.predict(X_va_cond)
        lgb_cond_metrics.append(evaluate_regression(y_gd_va, pred_lgb_c))
        
    def agg_reg(mlist):
        return {
            "mae": round(float(np.mean([m["mae"] for m in mlist])), 4),
            "rmse": round(float(np.mean([m["rmse"] for m in mlist])), 4),
            "pearson_r": round(float(np.mean([m["pearson_r"] for m in mlist])), 4)
        }
        
    results["two_stage_goal_diff"] = {
        "ridge_direct": agg_reg(ridge_direct_metrics),
        "ridge_conditioned": agg_reg(ridge_cond_metrics),
        "lightgbm_direct": agg_reg(lgb_direct_metrics),
        "lightgbm_conditioned": agg_reg(lgb_cond_metrics)
    }
    
    print(f"  Ridge Direct        -> MAE: {results['two_stage_goal_diff']['ridge_direct']['mae']:.4f} | RMSE: {results['two_stage_goal_diff']['ridge_direct']['rmse']:.4f} | Pearson r: {results['two_stage_goal_diff']['ridge_direct']['pearson_r']:.4f}")
    print(f"  Ridge Conditioned   -> MAE: {results['two_stage_goal_diff']['ridge_conditioned']['mae']:.4f} | RMSE: {results['two_stage_goal_diff']['ridge_conditioned']['rmse']:.4f} | Pearson r: {results['two_stage_goal_diff']['ridge_conditioned']['pearson_r']:.4f}")
    print(f"  LightGBM Direct     -> MAE: {results['two_stage_goal_diff']['lightgbm_direct']['mae']:.4f} | RMSE: {results['two_stage_goal_diff']['lightgbm_direct']['rmse']:.4f} | Pearson r: {results['two_stage_goal_diff']['lightgbm_direct']['pearson_r']:.4f}")
    print(f"  LightGBM Conditioned-> MAE: {results['two_stage_goal_diff']['lightgbm_conditioned']['mae']:.4f} | RMSE: {results['two_stage_goal_diff']['lightgbm_conditioned']['rmse']:.4f} | Pearson r: {results['two_stage_goal_diff']['lightgbm_conditioned']['pearson_r']:.4f}")

    # ==========================================================================
    # TASK 5D-3: PRODUCTION TRAINING & 2024/25 HOLDOUT EVALUATION
    # ==========================================================================
    print("\n" + "=" * 80)
    print(" TASK 5D-3: FULL DEVELOPMENT TRAINING & 2024/25 HOLDOUT EVALUATION ")
    print("=" * 80)
    
    all_dev_mask = merged["season"].isin(["2020-2021", "2021-2022", "2022-2023", "2023-2024"])
    test_mask = merged["season"] == "2024-2025"
    
    X_dev_raw = merged.loc[all_dev_mask, feature_cols].values
    y_dev_res = merged.loc[all_dev_mask, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
    y_dev_gd = merged.loc[all_dev_mask, "goal_difference_label"].values
    
    X_test_raw = merged.loc[test_mask, feature_cols].values
    y_test_res = merged.loc[test_mask, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
    y_test_gd = merged.loc[test_mask, "goal_difference_label"].values
    
    # Bet365 Bookmaker Implied Probabilities on 2024/25 Holdout
    odds_test = merged.loc[test_mask, ["implied_home_prob", "implied_draw_prob", "implied_away_prob"]].values
    m_odds = evaluate_with_threshold(odds_test, y_test_res, alpha=1.0)
    results["holdout_evaluation"]["bet365_market_odds"] = m_odds
    print(f"\n[BENCHMARK] Bet365 Market Odds (2024/25 Holdout):")
    print(f"  LogLoss: {m_odds['log_loss']:.4f} | Brier: {m_odds['brier_score']:.4f} | Acc: {m_odds['acc_std']:.2f}% | F1: {m_odds['macro_f1_std']:.2f}%")
    
    # Scale continuous features for neural net and logistic stacker
    scaler_prod = StandardScaler()
    X_dev_scaled = scaler_prod.fit_transform(X_dev_raw)
    X_test_scaled = scaler_prod.transform(X_test_raw)
    
    # 1. Train Production Level-0 Models on all 1,520 Dev Matches
    print("\n>>> Fitting Level-0 Production Models on all 1,520 development matches...")
    prod_cb = CatBoostClassifier(iterations=150, learning_rate=0.03, depth=4, l2_leaf_reg=5.0,
                                 loss_function="MultiClass", random_seed=42, verbose=0)
    prod_cb.fit(X_dev_raw, y_dev_res)
    test_p_cb = prod_cb.predict_proba(X_test_raw)
    m_test_cb = evaluate_with_threshold(test_p_cb, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["catboost"] = m_test_cb
    print(f"  Holdout CatBoost     -> LogLoss: {m_test_cb['log_loss']:.4f} | Acc(Thresh): {m_test_cb['acc_thresholded']:.2f}% | F1: {m_test_cb['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_cb['draw_recall_thresholded']:.2f}%")
    
    prod_xgb = XGBClassifier(**xgb_params)
    prod_xgb.fit(X_dev_raw, y_dev_res)
    test_p_xgb = prod_xgb.predict_proba(X_test_raw)
    m_test_xgb = evaluate_with_threshold(test_p_xgb, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["xgboost"] = m_test_xgb
    print(f"  Holdout XGBoost      -> LogLoss: {m_test_xgb['log_loss']:.4f} | Acc(Thresh): {m_test_xgb['acc_thresholded']:.2f}% | F1: {m_test_xgb['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_xgb['draw_recall_thresholded']:.2f}%")
    
    prod_lgb = LGBMClassifier(**lgb_params)
    prod_lgb.fit(X_dev_raw, y_dev_res)
    test_p_lgb = prod_lgb.predict_proba(X_test_raw)
    m_test_lgb = evaluate_with_threshold(test_p_lgb, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["lightgbm"] = m_test_lgb
    print(f"  Holdout LightGBM     -> LogLoss: {m_test_lgb['log_loss']:.4f} | Acc(Thresh): {m_test_lgb['acc_thresholded']:.2f}% | F1: {m_test_lgb['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_lgb['draw_recall_thresholded']:.2f}%")
    
    prod_ord_net = train_ordinal_net(X_dev_scaled, y_dev_res, y_dev_gd, epochs=45)
    test_p_ord = predict_ordinal_net(prod_ord_net, X_test_scaled)
    m_test_ord = evaluate_with_threshold(test_p_ord, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["match_ordinal_net"] = m_test_ord
    print(f"  Holdout OrdinalNet   -> LogLoss: {m_test_ord['log_loss']:.4f} | Acc(Thresh): {m_test_ord['acc_thresholded']:.2f}% | F1: {m_test_ord['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_ord['draw_recall_thresholded']:.2f}%")
    
    # 2. Level-1 Ensembles on 2024/25 Holdout
    # A. Simple Equal Blend
    top4_test_probs = [test_p_cb, test_p_xgb, test_p_lgb, test_p_ord]
    test_p_simple = np.mean(top4_test_probs, axis=0)
    m_test_simple = evaluate_with_threshold(test_p_simple, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["ensemble_simple_blend"] = m_test_simple
    print(f"\n  Holdout Simple Blend -> LogLoss: {m_test_simple['log_loss']:.4f} | Acc(Thresh): {m_test_simple['acc_thresholded']:.2f}% | F1: {m_test_simple['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_simple['draw_recall_thresholded']:.2f}%")
    
    # B. Optimal Simplex-Weighted Blend (Weights learned across walk-forward folds)
    test_p_weighted = np.zeros_like(test_p_cb)
    for i, w in enumerate(mean_weights):
        test_p_weighted += w * top4_test_probs[i]
    m_test_weighted = evaluate_with_threshold(test_p_weighted, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["ensemble_weighted_blend"] = m_test_weighted
    print(f"  Holdout Weight Blend -> LogLoss: {m_test_weighted['log_loss']:.4f} | Acc(Thresh): {m_test_weighted['acc_thresholded']:.2f}% | F1: {m_test_weighted['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_weighted['draw_recall_thresholded']:.2f}%")
    
    # C. GBDT-Only Super Blend (CatBoost + XGBoost + LightGBM, excluding neural net)
    test_p_gbdt3 = np.mean([test_p_cb, test_p_xgb, test_p_lgb], axis=0)
    m_test_gbdt3 = evaluate_with_threshold(test_p_gbdt3, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["ensemble_gbdt_trio"] = m_test_gbdt3
    print(f"  Holdout GBDT Trio    -> LogLoss: {m_test_gbdt3['log_loss']:.4f} | Acc(Thresh): {m_test_gbdt3['acc_thresholded']:.2f}% | F1: {m_test_gbdt3['macro_f1_thresholded']:.2f}% | Draw Rec: {m_test_gbdt3['draw_recall_thresholded']:.2f}%")
    
    # 3. Post-Hoc Probability Calibration (Temperature Scaling)
    # Fit TemperatureScaler on 2023/24 validation predictions, apply to 2024/25 holdout
    val_2324_mask = merged["season"] == "2023-2024"
    X_val23_raw = merged.loc[val_2324_mask, feature_cols].values
    y_val23_res = merged.loc[val_2324_mask, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
    
    val23_p_cb = prod_cb.predict_proba(X_val23_raw)
    val23_p_xgb = prod_xgb.predict_proba(X_val23_raw)
    val23_p_lgb = prod_lgb.predict_proba(X_val23_raw)
    val23_p_gbdt3 = np.mean([val23_p_cb, val23_p_xgb, val23_p_lgb], axis=0)
    
    # Convert probabilities to logits for TemperatureScaler
    eps = 1e-7
    val23_logits = np.log(np.clip(val23_p_gbdt3, eps, 1.0 - eps))
    test_logits = np.log(np.clip(test_p_gbdt3, eps, 1.0 - eps))
    
    temp_scaler = TemperatureScaler()
    temp_scaler.fit(val23_logits, y_val23_res)
    best_temp = temp_scaler.get_temperature()
    print(f"\n  Fitted Temperature Scaler: T = {best_temp:.4f}")
    
    calibrated_test_p = temp_scaler.predict_proba(test_logits)
    m_test_calibrated = evaluate_with_threshold(calibrated_test_p, y_test_res, alpha=1.70)
    results["holdout_evaluation"]["calibrated_gbdt_ensemble"] = m_test_calibrated
    results["holdout_evaluation"]["calibrated_gbdt_ensemble"]["temperature"] = round(best_temp, 4)
    print(f"  Holdout Calibrated Ensemble -> LogLoss: {m_test_calibrated['log_loss']:.4f} | Brier: {m_test_calibrated['brier_score']:.4f} | ECE: {m_test_calibrated['ece']:.4f} | Acc(Thresh): {m_test_calibrated['acc_thresholded']:.2f}% | F1: {m_test_calibrated['macro_f1_thresholded']:.2f}%")

    # 4. Production Two-Stage Goal Difference Model
    print("\n>>> Fitting Production Two-Stage Goal Difference Regressor...")
    p_dev_st1 = prod_cb.predict_proba(X_dev_raw)
    p_test_st1 = prod_cb.predict_proba(X_test_raw)
    
    cond_dev = np.column_stack([p_dev_st1, p_dev_st1[:, 0] - p_dev_st1[:, 2]])
    cond_test = np.column_stack([p_test_st1, p_test_st1[:, 0] - p_test_st1[:, 2]])
    
    X_dev_cond = np.hstack([X_dev_raw, cond_dev])
    X_test_cond = np.hstack([X_test_raw, cond_test])
    
    prod_gd_reg = LGBMRegressor(n_estimators=100, max_depth=2, reg_alpha=2.0, reg_lambda=3.0,
                                learning_rate=0.03, random_state=42, verbosity=-1)
    prod_gd_reg.fit(X_dev_cond, y_dev_gd)
    test_gd_pred = prod_gd_reg.predict(X_test_cond)
    gd_holdout_m = evaluate_regression(y_test_gd, test_gd_pred)
    results["holdout_evaluation"]["two_stage_goal_diff"] = gd_holdout_m
    print(f"  Holdout Two-Stage GD Regressor -> MAE: {gd_holdout_m['mae']:.4f} | RMSE: {gd_holdout_m['rmse']:.4f} | Pearson r: {gd_holdout_m['pearson_r']:.4f}")

    # ==========================================================================
    # TASK 5D-4: ARTIFACT PERSISTENCE
    # ==========================================================================
    print("\n" + "=" * 80)
    print(" TASK 5D-4: PERSISTING PRODUCTION ARTIFACTS ")
    print("=" * 80)
    
    # Save checkpoints into models/
    joblib.dump(prod_cb, MODELS_DIR / "catboost_production.joblib")
    joblib.dump(prod_xgb, MODELS_DIR / "xgboost_production.joblib")
    joblib.dump(prod_lgb, MODELS_DIR / "lightgbm_production.joblib")
    torch.save(prod_ord_net.state_dict(), MODELS_DIR / "ordinal_net_production.pt")
    joblib.dump(scaler_prod, MODELS_DIR / "scaler_production_61feat.joblib")
    joblib.dump(prod_gd_reg, MODELS_DIR / "two_stage_gd_model.joblib")
    temp_scaler.save(MODELS_DIR / "calibrator_phase5d.pt")
    
    # Save ensemble metadata
    ensemble_meta = {
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "features_count": len(feature_cols),
        "features": feature_cols,
        "base_models": ["CatBoost", "XGBoost", "LightGBM", "MatchOrdinalNet"],
        "simplex_weights": {
            "CatBoost": round(float(mean_weights[0]), 4),
            "XGBoost": round(float(mean_weights[1]), 4),
            "LightGBM": round(float(mean_weights[2]), 4),
            "MatchOrdinalNet": round(float(mean_weights[3]), 4)
        },
        "temperature": round(best_temp, 4),
        "threshold_alpha_draw": 1.70,
        "holdout_2024_25_results": results["holdout_evaluation"]
    }
    with open(MODELS_DIR / "best_ensemble_meta.json", "w") as f:
        json.dump(ensemble_meta, f, indent=2)
        
    # Update models/model_metadata.json with phase5d_holdout block while preserving existing keys
    meta_path = MODELS_DIR / "model_metadata.json"
    if meta_path.exists():
        with open(meta_path, "r") as f:
            existing_meta = json.load(f)
    else:
        existing_meta = {}
    existing_meta["phase5d_holdout_results"] = results["holdout_evaluation"]
    existing_meta["phase5d_features"] = feature_cols
    with open(meta_path, "w") as f:
        json.dump(existing_meta, f, indent=2)
        
    # Save results JSON
    out_file = Path("experiments/phase5d_results.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
        
    print(f"[OK] Production artifacts persisted to {MODELS_DIR.resolve()}")
    print(f"[OK] Full experiment results saved to {out_file.resolve()}")

if __name__ == "__main__":
    run_phase5d()
