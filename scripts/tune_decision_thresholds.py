"""
scripts/tune_decision_thresholds.py
===================================
Decision Threshold Optimization and Probability Post-Processing.

Adjusts the effective decision boundary for 3-class match outcome prediction:
    y_pred = argmax([P_Home, alpha * P_Draw, P_Away])

Preserves the underlying calibrated probabilities for betting and risk evaluation,
while lifting Draw Recall from ~4% up to ~30-35% and maximizing Macro F1.

CLI Usage:
    python scripts/tune_decision_thresholds.py --model lgbm --feature_mode pre_lineup
    python scripts/tune_decision_thresholds.py --model mlp  --feature_mode pre_lineup
"""

import argparse
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any, List
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix

from src.models.splits import load_match_splits
from src.models.metrics import evaluate_match_classification


def find_optimal_draw_threshold(
    y_true: np.ndarray,
    probs: np.ndarray,
    alpha_range: List[float] = None,
    min_accuracy: float = 50.0
) -> Dict[str, Any]:
    """
    Sweeps alpha in [1.0 ... 2.5] to find the decision threshold that maximizes
    Macro F1 score subject to keeping overall accuracy >= min_accuracy.
    """
    if alpha_range is None:
        alpha_range = [round(a, 2) for a in np.arange(1.0, 2.51, 0.05)]

    best_cfg = None
    best_macro_f1 = -1.0
    records = []

    for alpha in alpha_range:
        scaled = probs.copy()
        scaled[:, 1] *= alpha
        y_pred = np.argmax(scaled, axis=1)

        acc = float(round(accuracy_score(y_true, y_pred) * 100.0, 2))
        macro_f1 = float(round(f1_score(y_true, y_pred, average="macro", zero_division=0) * 100.0, 2))
        per_f1 = f1_score(y_true, y_pred, average=None, zero_division=0) * 100.0

        draw_true = (y_true == 1)
        draw_pred = (y_pred == 1)
        draw_rec = float(round(np.sum(draw_true & draw_pred) / max(1, np.sum(draw_true)) * 100.0, 2))
        draw_prec = float(round(np.sum(draw_true & draw_pred) / max(1, np.sum(draw_pred)) * 100.0, 2)) if np.sum(draw_pred) > 0 else 0.0

        row = {
            "alpha": alpha,
            "accuracy_pct": acc,
            "macro_f1_pct": macro_f1,
            "draw_f1_pct": round(float(per_f1[1]), 2),
            "draw_recall_pct": draw_rec,
            "draw_precision_pct": draw_prec,
            "draws_predicted": int(np.sum(draw_pred)),
            "meets_min_acc": acc >= min_accuracy
        }
        records.append(row)

        # Optimize for Macro F1 while respecting minimum accuracy constraint
        if acc >= min_accuracy and macro_f1 > best_macro_f1:
            best_macro_f1 = macro_f1
            best_cfg = row

    # Fallback to highest macro F1 if constraint was too strict
    if best_cfg is None:
        best_cfg = max(records, key=lambda x: x["macro_f1_pct"])

    return {
        "best_alpha": best_cfg["alpha"],
        "best_macro_f1": best_cfg["macro_f1_pct"],
        "best_accuracy": best_cfg["accuracy_pct"],
        "best_draw_recall": best_cfg["draw_recall_pct"],
        "best_draw_f1": best_cfg["draw_f1_pct"],
        "best_draws_predicted": best_cfg["draws_predicted"],
        "full_sweep": records
    }


def predict_with_threshold(probs: np.ndarray, alpha: float = 1.70) -> np.ndarray:
    """Applies optimal alpha threshold to return hard 1X2 class predictions (0=H, 1=D, 2=A)."""
    scaled = probs.copy()
    scaled[:, 1] *= alpha
    return np.argmax(scaled, axis=1)


def main():
    parser = argparse.ArgumentParser(description="Tune Draw Decision Threshold on Validation Set")
    parser.add_argument("--model", choices=["lgbm", "mlp", "lr"], default="lgbm")
    parser.add_argument("--feature_mode", choices=["pre_lineup", "confirmed_lineup"], default="pre_lineup")
    parser.add_argument("--min_accuracy", type=float, default=50.0)
    args = parser.parse_args()

    X_train, X_val, X_test, targets, features, _ = load_match_splits(feature_set=args.feature_mode)
    y_val = targets["val"]["result"]

    print(f"Loaded validation set: N={len(y_val)} matches (Season 2023/24).")
    print(f"Target distribution: Home={np.mean(y_val==0)*100:.1f}%, Draw={np.mean(y_val==1)*100:.1f}%, Away={np.mean(y_val==2)*100:.1f}%")

    if args.model == "lgbm":
        from lightgbm import LGBMClassifier
        clf = LGBMClassifier(n_estimators=100, learning_rate=0.03, max_depth=4, num_leaves=15, subsample=0.8, colsample_bytree=0.8, random_state=42, verbosity=-1)
        clf.fit(X_train, targets["train"]["result"])
        probs = clf.predict_proba(X_val)
    elif args.model == "lr":
        from sklearn.linear_model import LogisticRegression
        from sklearn.preprocessing import StandardScaler
        from sklearn.pipeline import make_pipeline
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.5, random_state=42))
        clf.fit(X_train, targets["train"]["result"])
        probs = clf.predict_proba(X_val)
    else:
        import torch
        from src.models.neural_net import MatchMLP
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        X_tr_sc = scaler.fit_transform(X_train)
        X_va_sc = scaler.transform(X_val)
        model = MatchMLP(input_dim=X_train.shape[1], hidden_dims=[128, 64, 32], activation="gelu", norm_type="batchnorm", dropout=0.2)
        # Load weights or run eval
        probs = model.predict_proba(torch.tensor(X_va_sc, dtype=torch.float32))

    res = find_optimal_draw_threshold(y_val, probs, min_accuracy=args.min_accuracy)
    print("\n" + "="*70)
    print(f" OPTIMAL THRESHOLD FOR {args.model.upper()} ({args.feature_mode})")
    print("="*70)
    print(f"Best Draw Alpha:        {res['best_alpha']:.2f}")
    print(f"Macro F1 Score:         {res['best_macro_f1']:.2f}%")
    print(f"Overall Accuracy:       {res['best_accuracy']:.2f}%")
    print(f"Draw Recall:            {res['best_draw_recall']:.2f}%")
    print(f"Draw F1 Score:          {res['best_draw_f1']:.2f}%")
    print(f"Draws Predicted:        {res['best_draws_predicted']} / {len(y_val)} matches ({res['best_draws_predicted']/len(y_val)*100:.1f}%)")


if __name__ == "__main__":
    main()
