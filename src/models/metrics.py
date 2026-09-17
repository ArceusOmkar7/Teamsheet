"""
src/models/metrics.py
======================
Evaluation Metric Functions for Match and Player Prediction.

  multi_class_brier_score(y_true, y_prob)
      → Brier score for H/D/A: mean squared error between one-hot labels and probs.
        Range [0, 2]. Lower is better. Perfect predictions = 0.0.

  evaluate_match_classification(y_true, y_prob)
      → Returns dict: log_loss (lower=better), brier_score (lower=better),
        accuracy_pct (higher=better), macro_f1_pct (higher=better).

  evaluate_regression(y_true, y_pred)
      → Returns dict: mae, rmse (both lower=better), pearson_r (higher=better).
        Used for goal difference and player minutes regression heads.

  evaluate_player_performance(y_true, y_pred, meta_df)
      → Returns dict: mae, rmse, spearman_r, top_5_precision_pct.
        top_5_precision_pct — per match, what fraction of the 5 highest-predicted
        players actually appear in the 5 highest-scoring players.

  evaluate_binary(y_true, y_prob)
      → Returns dict: roc_auc, pr_auc, f1_score_pct.
        Used for goal involvement and availability binary tasks.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, accuracy_score, f1_score, mean_absolute_error, mean_squared_error, roc_auc_score, average_precision_score
from scipy.stats import spearmanr, pearsonr

def multi_class_brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """
    Computes multi-class Brier score: (1/N) * sum_i sum_k (p_ik - y_ik)^2.
    y_true: 1D array of class indices (0, 1, 2).
    y_prob: 2D array of predicted probabilities (shape N x 3).
    """
    n_classes = y_prob.shape[1]
    y_one_hot = np.eye(n_classes)[y_true]
    brier = np.mean(np.sum((y_prob - y_one_hot) ** 2, axis=1))
    return float(round(brier, 4))

def evaluate_match_classification(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    """
    Comprehensive evaluation of match outcome classification (Home / Draw / Away).
    """
    # Clip probabilities to prevent log(0)
    eps = 1e-15
    y_prob_clipped = np.clip(y_prob, eps, 1.0 - eps)
    y_prob_clipped = y_prob_clipped / y_prob_clipped.sum(axis=1, keepdims=True)
    
    y_pred = np.argmax(y_prob, axis=1)
    
    loss = float(round(log_loss(y_true, y_prob_clipped), 4))
    brier = multi_class_brier_score(y_true, y_prob_clipped)
    acc = float(round(accuracy_score(y_true, y_pred) * 100.0, 2))
    f1 = float(round(f1_score(y_true, y_pred, average="macro") * 100.0, 2))
    
    # Class-specific metrics (0: Home, 1: Draw, 2: Away)
    per_class_f1 = f1_score(y_true, y_pred, average=None, zero_division=0) * 100.0
    home_f1 = float(round(per_class_f1[0], 2)) if len(per_class_f1) > 0 else 0.0
    draw_f1 = float(round(per_class_f1[1], 2)) if len(per_class_f1) > 1 else 0.0
    away_f1 = float(round(per_class_f1[2], 2)) if len(per_class_f1) > 2 else 0.0

    draw_true_mask = (y_true == 1)
    draw_pred_mask = (y_pred == 1)
    draw_recall = float(round(np.sum(draw_true_mask & draw_pred_mask) / max(1, np.sum(draw_true_mask)) * 100.0, 2))
    draw_precision = float(round(np.sum(draw_true_mask & draw_pred_mask) / max(1, np.sum(draw_pred_mask)) * 100.0, 2)) if np.sum(draw_pred_mask) > 0 else 0.0

    return {
        "log_loss": loss,
        "brier_score": brier,
        "accuracy_pct": acc,
        "macro_f1_pct": f1,
        "home_f1_pct": home_f1,
        "draw_f1_pct": draw_f1,
        "away_f1_pct": away_f1,
        "draw_recall_pct": draw_recall,
        "draw_precision_pct": draw_precision,
    }

def evaluate_regression(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """
    Comprehensive evaluation of scoreline regression (Goal Difference / Performance Score / Minutes).
    """
    mae = float(round(mean_absolute_error(y_true, y_pred), 3))
    rmse = float(round(np.sqrt(mean_squared_error(y_true, y_pred)), 3))
    
    if len(y_true) > 1 and np.std(y_pred) > 1e-8:
        r, _ = pearsonr(y_true, y_pred)
        p_corr = float(round(r, 3))
    else:
        p_corr = 0.0
        
    return {
        "mae": mae,
        "rmse": rmse,
        "pearson_r": p_corr
    }

def evaluate_player_performance(y_true: np.ndarray, y_pred: np.ndarray, meta_df: pd.DataFrame = None) -> dict:
    """
    Evaluates player fantasy/performance score predictions with ranking metrics.
    """
    reg_metrics = evaluate_regression(y_true, y_pred)
    
    # Spearman rank correlation
    if len(y_true) > 1 and np.std(y_pred) > 1e-8:
        sr, _ = spearmanr(y_true, y_pred)
        rank_corr = float(round(sr, 3))
    else:
        rank_corr = 0.0
        
    # Top-K precision (Top 5 actual vs Top 5 predicted per match)
    top_5_prec = 0.0
    if meta_df is not None and "match_id" in meta_df.columns:
        m_ids = meta_df["match_id"].values
        df_eval = pd.DataFrame({"match_id": m_ids, "actual": y_true, "pred": y_pred})
        
        prec_list = []
        for m_id, group in df_eval.groupby("match_id"):
            if len(group) >= 10:
                top_actual = set(group.sort_values(by="actual", ascending=False).head(5).index)
                top_pred = set(group.sort_values(by="pred", ascending=False).head(5).index)
                overlap = len(top_actual.intersection(top_pred)) / 5.0
                prec_list.append(overlap)
        top_5_prec = float(round(np.mean(prec_list) * 100.0, 2)) if prec_list else 0.0

    return {
        "mae": reg_metrics["mae"],
        "rmse": reg_metrics["rmse"],
        "spearman_r": rank_corr,
        "top_5_precision_pct": top_5_prec
    }

def evaluate_binary(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    """
    Evaluates binary classification targets (Availability / Over 2.5 / Goal Involvement).
    """
    y_prob_clipped = np.clip(y_prob, 1e-15, 1.0 - 1e-15)
    y_pred = (y_prob >= 0.5).astype(int)
    
    auc = float(round(roc_auc_score(y_true, y_prob_clipped), 3)) if len(np.unique(y_true)) > 1 else 0.5
    pr_auc = float(round(average_precision_score(y_true, y_prob_clipped), 3)) if len(np.unique(y_true)) > 1 else float(np.mean(y_true))
    f1 = float(round(f1_score(y_true, y_pred, zero_division=0) * 100.0, 2))
    
    return {
        "roc_auc": auc,
        "pr_auc": pr_auc,
        "f1_score_pct": f1
    }
