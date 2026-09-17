"""
experiments/run_phase5c.py
==========================
Phase 5C: Architecture Experiments

Evaluates:
  1. Modern GBDT Optimization (5C-1):
     - CatBoost vs LightGBM vs XGBoost with Optuna Bayesian hyperparameter search
       over walk-forward cross-validation folds.
  2. Tabular Neural Architecture: DenseResNet vs Standard MatchMLP (5C-2):
     - Residual skip connections [x + Block(x)] to enable deeper tabular feature reuse.
  3. Discrete / Ordinal Goal Difference Margin Head (5C-3):
     - Discretized 7-class margin classification vs continuous Huber loss.
"""

import sys
import json
import time
import optuna
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Tuple

import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from sklearn.preprocessing import StandardScaler
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from src.utils.config import PROCESSED_DIR
from src.models.splits import get_match_walk_forward_splits, PRE_LINEUP_MATCH_FEATURES
from src.models.metrics import evaluate_match_classification, evaluate_regression
from src.models.train_nn_kfold import train_match_epoch, eval_match
from experiments.run_phase5b import compute_phase5b_candidate_features, prune_collinear_features

optuna.logging.set_verbosity(optuna.logging.WARNING)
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
    
    return {
        "log_loss": m["log_loss"],
        "brier_score": m["brier_score"],
        "acc_std": m["accuracy_pct"],
        "macro_f1_std": m["macro_f1_pct"],
        "acc_thresholded": acc,
        "macro_f1_thresholded": macro_f1,
        "draw_recall_thresholded": draw_rec,
        "draw_precision_thresholded": draw_prec
    }

# ==============================================================================
# 1. TABULAR RESNET ARCHITECTURE (TASK 5C-2)
# ==============================================================================
class TabularResNetBlock(nn.Module):
    """
    Modern Tabular ResNet Block (Gorishniy et al. NeurIPS 2021).
    Linear -> LayerNorm -> Activation -> Dropout -> Linear -> Dropout + Residual
    """
    def __init__(self, dim: int, dropout: float = 0.25):
        super().__init__()
        self.norm = nn.LayerNorm(dim)
        self.linear1 = nn.Linear(dim, dim)
        self.act = nn.GELU()
        self.drop1 = nn.Dropout(dropout)
        self.linear2 = nn.Linear(dim, dim)
        self.drop2 = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        out = self.norm(x)
        out = self.linear1(out)
        out = self.act(out)
        out = self.drop1(out)
        out = self.linear2(out)
        out = self.drop2(out)
        return residual + out

class MatchResNet(nn.Module):
    """
    Multi-Task Tabular ResNet with residual skip connections.
    """
    def __init__(
        self,
        input_dim: int = 61,
        hidden_dim: int = 64,
        num_blocks: int = 2,
        dropout: float = 0.25
    ):
        super().__init__()
        self.embedding = nn.Linear(input_dim, hidden_dim)
        self.blocks = nn.ModuleList([TabularResNetBlock(hidden_dim, dropout) for _ in range(num_blocks)])
        self.head_norm = nn.LayerNorm(hidden_dim)
        self.head_act = nn.GELU()
        
        self.head_outcome = nn.Linear(hidden_dim, 3)
        self.head_goal_diff = nn.Linear(hidden_dim, 1)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        feat = self.embedding(x)
        for block in self.blocks:
            feat = block(feat)
        feat = self.head_act(self.head_norm(feat))
        logits = self.head_outcome(feat)
        pred_gd = self.head_goal_diff(feat)
        return logits, pred_gd

# ==============================================================================
# 2. ORDINAL / DISCRETE GOAL MARGIN ARCHITECTURE (TASK 5C-3)
# ==============================================================================
class MatchOrdinalNet(nn.Module):
    """
    Predicts:
      1. Outcome logits (H, D, A)
      2. 7-Class discrete margin logits: [-3, -2, -1, 0, +1, +2, +3]
    Couples margin class 3 (0 diff) explicitly to Draw prediction.
    """
    def __init__(self, input_dim: int = 61, hidden_dim: int = 64, dropout: float = 0.25):
        super().__init__()
        self.backbone = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.LayerNorm(hidden_dim // 2),
            nn.GELU(),
            nn.Dropout(dropout)
        )
        self.head_outcome = nn.Linear(hidden_dim // 2, 3)
        self.head_margin = nn.Linear(hidden_dim // 2, 7) # 7 margin classes

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        feat = self.backbone(x)
        logits_1x2 = self.head_outcome(feat)
        logits_margin = self.head_margin(feat)
        return logits_1x2, logits_margin

def map_gd_to_7class(gd_array: np.ndarray) -> np.ndarray:
    """Clips goal diff to [-3, +3] and shifts to class index [0..6]."""
    clipped = np.clip(np.round(gd_array), -3, 3)
    return (clipped + 3).astype(int)

# ==============================================================================
# RUN SUITE
# ==============================================================================
def run_experiments():
    print("="*80)
    print("      PHASE 5C: MODERN GBDT & TABULAR NEURAL ARCHITECTURES       ")
    print("="*80)
    
    # 1. Prepare Enriched 61-Feature Matrix
    cand_df = compute_phase5b_candidate_features()
    mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    retained_cols, _ = prune_collinear_features(cand_df, mf_df, threshold=0.85)
    merged = pd.merge(mf_df, cand_df, on="match_id")
    
    feature_cols = PRE_LINEUP_MATCH_FEATURES + retained_cols
    print(f"\nFeature set: {len(feature_cols)} features (52 base + {len(retained_cols)} 5B signals)")
    
    results = {}

    # --------------------------------------------------------------------------
    # EXPERIMENT 5C-1: MODERN GBDT TUNING (CatBoost vs LightGBM vs XGBoost)
    # --------------------------------------------------------------------------
    print("\n" + "="*80)
    print(" EXPERIMENT 5C-1: MODERN GBDT COMPARISON & OPTUNA TUNING ")
    print("="*80)
    
    # A. CatBoost Benchmark
    print("\n>>> 1. Benchmarking CatBoost Classifier across Walk-Forward Folds...")
    cb_metrics = []
    for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        X_tr = merged.loc[tr_idx, feature_cols].values
        X_va = merged.loc[va_idx, feature_cols].values
        y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        
        cb = CatBoostClassifier(
            iterations=150,
            learning_rate=0.03,
            depth=4,
            l2_leaf_reg=5.0,
            loss_function="MultiClass",
            random_seed=42,
            verbose=0
        )
        cb.fit(X_tr, y_tr)
        cb_probs = cb.predict_proba(X_va)
        cb_m = evaluate_with_threshold(cb_probs, y_va, alpha=1.70)
        cb_metrics.append(cb_m)
        
    cb_agg = {
        "model": "CatBoost (Depth=4, L2=5.0, Iters=150)",
        "wf_log_loss": round(float(np.mean([m["log_loss"] for m in cb_metrics])), 4),
        "wf_brier": round(float(np.mean([m["brier_score"] for m in cb_metrics])), 4),
        "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in cb_metrics])), 2),
        "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in cb_metrics])), 2),
        "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in cb_metrics])), 2),
    }
    print(f"  CatBoost -> LogLoss: {cb_agg['wf_log_loss']:.4f} | Acc(Thresh): {cb_agg['wf_acc_thresholded']:.2f}% | Macro F1: {cb_agg['wf_macro_f1_thresholded']:.2f}% | Draw Rec: {cb_agg['wf_draw_recall_thresholded']:.2f}%")
    results["catboost"] = cb_agg

    # B. Optuna Bayesian Optimization for LightGBM
    print("\n>>> 2. Running Optuna Bayesian Optimization for LightGBM (25 trials)...")
    def objective_lgb(trial):
        lr = trial.suggest_float("learning_rate", 0.015, 0.06, log=True)
        num_leaves = trial.suggest_int("num_leaves", 6, 14)
        max_depth = trial.suggest_int("max_depth", 2, 4)
        colsample = trial.suggest_float("colsample_bytree", 0.55, 0.80)
        subsample = trial.suggest_float("subsample", 0.65, 0.90)
        reg_alpha = trial.suggest_float("reg_alpha", 0.5, 4.0)
        reg_lambda = trial.suggest_float("reg_lambda", 1.0, 6.0)
        min_child = trial.suggest_int("min_child_samples", 20, 40)
        
        cv_losses = []
        for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
            X_tr = merged.loc[tr_idx, feature_cols].values
            X_va = merged.loc[va_idx, feature_cols].values
            y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            
            clf = LGBMClassifier(
                n_estimators=100, learning_rate=lr, num_leaves=num_leaves, max_depth=max_depth,
                colsample_bytree=colsample, subsample=subsample, reg_alpha=reg_alpha,
                reg_lambda=reg_lambda, min_child_samples=min_child, random_state=42, verbosity=-1
            )
            clf.fit(X_tr, y_tr)
            probs = clf.predict_proba(X_va)
            m = evaluate_match_classification(y_va, probs)
            cv_losses.append(m["log_loss"])
        return float(np.mean(cv_losses))

    study_lgb = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42))
    study_lgb.optimize(objective_lgb, n_trials=25, show_progress_bar=False)
    best_lgb_params = study_lgb.best_params
    print(f"  Best LightGBM Trial: LogLoss = {study_lgb.best_value:.4f}")
    print(f"  Parameters: {best_lgb_params}")
    
    # Evaluate Best LightGBM with Thresholding
    best_lgb_metrics = []
    for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        X_tr = merged.loc[tr_idx, feature_cols].values
        X_va = merged.loc[va_idx, feature_cols].values
        y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        clf = LGBMClassifier(n_estimators=100, random_state=42, verbosity=-1, **best_lgb_params)
        clf.fit(X_tr, y_tr)
        m = evaluate_with_threshold(clf.predict_proba(X_va), y_va, alpha=1.70)
        best_lgb_metrics.append(m)
        
    results["optuna_lightgbm"] = {
        "model": "LightGBM Optuna-Tuned",
        "best_params": best_lgb_params,
        "wf_log_loss": round(float(np.mean([m["log_loss"] for m in best_lgb_metrics])), 4),
        "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in best_lgb_metrics])), 2),
        "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in best_lgb_metrics])), 2),
        "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in best_lgb_metrics])), 2),
    }
    print(f"  Optuna LightGBM -> LogLoss: {results['optuna_lightgbm']['wf_log_loss']} | Acc: {results['optuna_lightgbm']['wf_acc_thresholded']}% | F1: {results['optuna_lightgbm']['wf_macro_f1_thresholded']}%")

    # C. Optuna Bayesian Optimization for XGBoost
    print("\n>>> 3. Running Optuna Bayesian Optimization for XGBoost (20 trials)...")
    def objective_xgb(trial):
        lr = trial.suggest_float("learning_rate", 0.015, 0.05, log=True)
        max_depth = trial.suggest_int("max_depth", 2, 4)
        colsample = trial.suggest_float("colsample_bytree", 0.55, 0.80)
        subsample = trial.suggest_float("subsample", 0.65, 0.90)
        reg_alpha = trial.suggest_float("reg_alpha", 0.5, 4.0)
        reg_lambda = trial.suggest_float("reg_lambda", 1.0, 6.0)
        
        cv_losses = []
        for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
            X_tr = merged.loc[tr_idx, feature_cols].values
            X_va = merged.loc[va_idx, feature_cols].values
            y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            
            clf = XGBClassifier(
                n_estimators=100, learning_rate=lr, max_depth=max_depth,
                colsample_bytree=colsample, subsample=subsample, reg_alpha=reg_alpha,
                reg_lambda=reg_lambda, random_state=42, verbosity=0
            )
            clf.fit(X_tr, y_tr)
            probs = clf.predict_proba(X_va)
            m = evaluate_match_classification(y_va, probs)
            cv_losses.append(m["log_loss"])
        return float(np.mean(cv_losses))

    study_xgb = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=42))
    study_xgb.optimize(objective_xgb, n_trials=20, show_progress_bar=False)
    best_xgb_params = study_xgb.best_params
    print(f"  Best XGBoost Trial: LogLoss = {study_xgb.best_value:.4f}")
    
    best_xgb_metrics = []
    for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        X_tr = merged.loc[tr_idx, feature_cols].values
        X_va = merged.loc[va_idx, feature_cols].values
        y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        clf = XGBClassifier(n_estimators=100, random_state=42, verbosity=0, **best_xgb_params)
        clf.fit(X_tr, y_tr)
        m = evaluate_with_threshold(clf.predict_proba(X_va), y_va, alpha=1.70)
        best_xgb_metrics.append(m)
        
    results["optuna_xgboost"] = {
        "model": "XGBoost Optuna-Tuned",
        "best_params": best_xgb_params,
        "wf_log_loss": round(float(np.mean([m["log_loss"] for m in best_xgb_metrics])), 4),
        "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in best_xgb_metrics])), 2),
        "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in best_xgb_metrics])), 2),
        "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in best_xgb_metrics])), 2),
    }
    print(f"  Optuna XGBoost  -> LogLoss: {results['optuna_xgboost']['wf_log_loss']} | Acc: {results['optuna_xgboost']['wf_acc_thresholded']}% | F1: {results['optuna_xgboost']['wf_macro_f1_thresholded']}%")

    # --------------------------------------------------------------------------
    # EXPERIMENT 5C-2: MatchResNet vs MatchMLP (TABULAR RESNET)
    # --------------------------------------------------------------------------
    print("\n" + "="*80)
    print(" EXPERIMENT 5C-2: MatchResNet vs MatchMLP (TABULAR RESIDUAL CONNECTIONS) ")
    print("="*80)
    
    # Train MatchResNet across walk-forward folds
    resnet_metrics = []
    set_seed(42)
    
    for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        X_tr_raw = merged.loc[tr_idx, feature_cols].values
        X_va_raw = merged.loc[va_idx, feature_cols].values
        y_res_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_gd_tr = merged.loc[tr_idx, "goal_difference_label"].values
        y_res_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_gd_va = merged.loc[va_idx, "goal_difference_label"].values
        
        scaler = StandardScaler()
        X_tr = scaler.fit_transform(X_tr_raw)
        X_va = scaler.transform(X_va_raw)
        
        from src.models.neural_net import MatchDataset
        ds_tr = MatchDataset(X_tr, y_res_tr, y_gd_tr)
        loader = DataLoader(ds_tr, batch_size=32, shuffle=True)
        
        model = MatchResNet(input_dim=len(feature_cols), hidden_dim=64, num_blocks=2, dropout=0.25).to(DEVICE)
        opt = optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
        sched = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=40)
        criterion_ce = nn.CrossEntropyLoss()
        criterion_huber = nn.HuberLoss(delta=1.0)
        
        for epoch in range(40):
            train_match_epoch(model, loader, opt, criterion_ce, criterion_huber, sched, w_gd=0.25)
            
        m_std, _, probs, _ = eval_match(model, X_va, y_res_va, y_gd_va)
        resnet_m = evaluate_with_threshold(probs, y_res_va, alpha=1.70)
        resnet_metrics.append(resnet_m)
        
    results["match_resnet"] = {
        "model": "MatchResNet (2 Blocks, Dim=64, Dropout=0.25)",
        "wf_log_loss": round(float(np.mean([m["log_loss"] for m in resnet_metrics])), 4),
        "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in resnet_metrics])), 2),
        "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in resnet_metrics])), 2),
        "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in resnet_metrics])), 2),
    }
    print(f"  MatchResNet -> LogLoss: {results['match_resnet']['wf_log_loss']:.4f} | Acc: {results['match_resnet']['wf_acc_thresholded']:.2f}% | Macro F1: {results['match_resnet']['wf_macro_f1_thresholded']:.2f}%")

    # --------------------------------------------------------------------------
    # EXPERIMENT 5C-3: DISCRETE 7-CLASS GOAL MARGIN HEAD
    # --------------------------------------------------------------------------
    print("\n" + "="*80)
    print(" EXPERIMENT 5C-3: DISCRETE 7-CLASS GOAL MARGIN CLASSIFICATION HEAD ")
    print("="*80)
    
    ordinal_metrics = []
    set_seed(42)
    
    class OrdinalDataset(Dataset):
        def __init__(self, X, y_1x2, y_margin):
            self.X = torch.tensor(X, dtype=torch.float32)
            self.y_1x2 = torch.tensor(y_1x2, dtype=torch.long)
            self.y_margin = torch.tensor(y_margin, dtype=torch.long)
        def __len__(self): return len(self.X)
        def __getitem__(self, idx): return self.X[idx], self.y_1x2[idx], self.y_margin[idx]
        
    for fold, tr_idx, va_idx, _, _ in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
        X_tr_raw = merged.loc[tr_idx, feature_cols].values
        X_va_raw = merged.loc[va_idx, feature_cols].values
        y_res_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        y_gd_tr = map_gd_to_7class(merged.loc[tr_idx, "goal_difference_label"].values)
        y_res_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
        
        scaler = StandardScaler()
        X_tr = scaler.fit_transform(X_tr_raw)
        X_va = scaler.transform(X_va_raw)
        
        ds_tr = OrdinalDataset(X_tr, y_res_tr, y_gd_tr)
        loader = DataLoader(ds_tr, batch_size=32, shuffle=True)
        
        model = MatchOrdinalNet(input_dim=len(feature_cols), hidden_dim=64, dropout=0.25).to(DEVICE)
        opt = optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
        sched = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=40)
        criterion_ce = nn.CrossEntropyLoss()
        
        model.train()
        for epoch in range(40):
            for X_b, y_1x2_b, y_mar_b in loader:
                X_b, y_1x2_b, y_mar_b = X_b.to(DEVICE), y_1x2_b.to(DEVICE), y_mar_b.to(DEVICE)
                opt.zero_grad()
                l_1x2, l_mar = model(X_b)
                loss = criterion_ce(l_1x2, y_1x2_b) + 0.25 * criterion_ce(l_mar, y_mar_b)
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                opt.step()
            sched.step()
            
        model.eval()
        with torch.no_grad():
            l_1x2_va, _ = model(torch.tensor(X_va, dtype=torch.float32).to(DEVICE))
            probs = torch.softmax(l_1x2_va, dim=-1).cpu().numpy()
            
        ord_m = evaluate_with_threshold(probs, y_res_va, alpha=1.70)
        ordinal_metrics.append(ord_m)
        
    results["ordinal_head_net"] = {
        "model": "MatchOrdinalNet (7-Class Discrete Margin Head)",
        "wf_log_loss": round(float(np.mean([m["log_loss"] for m in ordinal_metrics])), 4),
        "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in ordinal_metrics])), 2),
        "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in ordinal_metrics])), 2),
        "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in ordinal_metrics])), 2),
    }
    print(f"  OrdinalNet  -> LogLoss: {results['ordinal_head_net']['wf_log_loss']:.4f} | Acc: {results['ordinal_head_net']['wf_acc_thresholded']:.2f}% | Macro F1: {results['ordinal_head_net']['wf_macro_f1_thresholded']:.2f}%")

    # Save complete results
    out_file = Path("experiments/phase5c_results.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n[OK] Complete Phase 5C results saved to {out_file.resolve()}")

if __name__ == "__main__":
    run_experiments()
