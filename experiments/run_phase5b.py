"""
experiments/run_phase5b.py
==========================
Phase 5B: Feature Engineering - The Missing Signals

Implements, Prunes, and Benchmarks:
  1. Style & Tactical Matchups (5B-1):
     - Corners & Set-Piece Threat (corners_diff_last_5, set_piece_corner_edge_home)
     - Tactical Fouls & Pressing Aggression (fouls_diff_last_5)
     - Shot on Target Quality & Directness (sot_ratio_diff_last_5)
  2. Squad Depth & Fatigue Differentials (5B-2):
     - Starter Fatigue 14-day Accumulation (starter_fatigue_diff_14d)
     - Bench Depth Quality Score (bench_quality_diff)
     - Key Starter Absence Impact (star_absence_diff)
  3. Interaction & Non-Linear Terms (5B-3):
     - Elo x Rest Day Interaction (elo_x_rest_diff)
     - Home Ground Fortress Index (home_venue_fortress)
     - Attack Dominance Ratio (attack_dominance_ratio)
  4. Collinearity Pruning & Regularization Mandate (5B-4):
     - Prunes features with Pearson |r| > 0.85
     - Enforces L1 (reg_alpha) + L2 (reg_lambda) penalties, shallow trees (max_depth=3),
       colsample_bytree=0.70, and leaf size floor (min_child_samples=25)
     - Compares Walk-Forward performance against Phase 5A baseline.
"""

import sys
import json
import time
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Tuple

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

from src.utils.config import PROCESSED_DIR, RAW_FOOTBALL_DATA_DIR
from src.preprocessing.entity_resolver import resolve_team_id
from src.models.splits import (
    load_match_splits,
    get_match_walk_forward_splits,
    PRE_LINEUP_MATCH_FEATURES
)
from src.models.metrics import evaluate_match_classification
from src.models.neural_net import MatchDataset, MatchMLP
from src.models.train_nn_kfold import train_match_epoch, eval_match

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def set_seed(seed=42):
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ==============================================================================
# 1. FEATURE GENERATION (LEAK-FREE)
# ==============================================================================
def compute_phase5b_candidate_features() -> pd.DataFrame:
    """
    Computes candidate features with strict temporal isolation (shift(1), t < T).
    Returns DataFrame indexed by match_id.
    """
    print("\n>>> 1. Engineering Phase 5B Candidate Features...")
    matches_df = pd.read_csv(PROCESSED_DIR / "matches.csv")
    matches_df["date_dt"] = pd.to_datetime(matches_df["date"])
    matches_df = matches_df.sort_values(by=["date_dt", "match_id"]).reset_index(drop=True)
    
    # --------------------------------------------------------------------------
    # A. Team-Level Corners, Fouls, and SOT from Football-Data
    # --------------------------------------------------------------------------
    fb_path = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
    fb_df = pd.read_csv(fb_path)
    fb_df["date_str"] = pd.to_datetime(fb_df["Date"], dayfirst=True, errors="coerce").dt.strftime("%Y-%m-%d")
    fb_df["h_code"] = [resolve_team_id(x) for x in fb_df["HomeTeam"]]
    fb_df["a_code"] = [resolve_team_id(x) for x in fb_df["AwayTeam"]]
    
    match_events_map = {}
    for _, r in fb_df.iterrows():
        k = (r["date_str"], r["h_code"], r["a_code"])
        match_events_map[k] = {
            "HC": r.get("HC", 5.3),
            "AC": r.get("AC", 4.5),
            "HF": r.get("HF", 10.5),
            "AF": r.get("AF", 10.5),
            "HST": r.get("HST", 4.5),
            "AST": r.get("AST", 4.0),
        }
        
    team_events = []
    for _, row in matches_df.iterrows():
        m_id = row["match_id"]
        date_dt = row["date_dt"]
        h_team = row["home_team_id"]
        a_team = row["away_team_id"]
        
        ev = match_events_map.get((row["date"], h_team, a_team), {})
        hc = ev.get("HC", 5.3)
        ac = ev.get("AC", 4.5)
        hf = ev.get("HF", 10.5)
        af = ev.get("AF", 10.5)
        hst = ev.get("HST", 4.5)
        ast = ev.get("AST", 4.0)
        
        team_events.append({
            "match_id": m_id, "date_dt": date_dt, "team_id": h_team, "is_home": 1,
            "corners_for": float(hc), "corners_against": float(ac),
            "fouls_for": float(hf), "fouls_against": float(af),
            "sot_for": float(hst), "sot_against": float(ast)
        })
        team_events.append({
            "match_id": m_id, "date_dt": date_dt, "team_id": a_team, "is_home": 0,
            "corners_for": float(ac), "corners_against": float(hc),
            "fouls_for": float(af), "fouls_against": float(hf),
            "sot_for": float(ast), "sot_against": float(hst)
        })
        
    events_df = pd.DataFrame(team_events).sort_values(by=["date_dt", "match_id"]).reset_index(drop=True)
    
    # Compute rolling stats strictly on past matches
    team_rolling = {}
    for team_id, group in events_df.groupby("team_id"):
        group = group.sort_values(by="date_dt").reset_index(drop=True)
        for i in range(len(group)):
            curr = group.iloc[i]
            m_id = curr["match_id"]
            past = group.iloc[:i]
            k = min(len(past), 5)
            if k > 0:
                l5 = past.tail(k)
                cf = l5["corners_for"].sum() + (5 - k) * 5.3
                ca = l5["corners_against"].sum() + (5 - k) * 5.3
                ff = l5["fouls_for"].sum() + (5 - k) * 10.5
                sot = l5["sot_for"].sum() + (5 - k) * 4.5
            else:
                cf = 5.3 * 5
                ca = 5.3 * 5
                ff = 10.5 * 5
                sot = 4.5 * 5
                
            team_rolling[(m_id, team_id)] = {
                "corners_for_l5": cf,
                "corners_against_l5": ca,
                "fouls_for_l5": ff,
                "sot_for_l5": sot
            }
            
    # --------------------------------------------------------------------------
    # B. Squad Depth, Starter Fatigue & Star Absence from player_features.csv
    # --------------------------------------------------------------------------
    pf_df = pd.read_csv(PROCESSED_DIR / "player_features.csv")
    squad_metrics = {}
    
    for (m_id, is_h), group in pf_df.groupby(["match_id", "is_home"]):
        prefix = "home" if is_h == 1 else "away"
        if m_id not in squad_metrics:
            squad_metrics[m_id] = {}
            
        squad_sorted = group.sort_values(by=["start_rate_last_5", "perf_score_last_5"], ascending=False)
        starters = squad_sorted.head(11)
        bench = squad_sorted.iloc[11:18]
        
        # 1. Starter Fatigue: 14-day minutes average
        starter_min_14 = float(starters["minutes_last_14_days"].mean()) if "minutes_last_14_days" in starters.columns else 180.0
        
        # 2. Bench Depth Quality
        bench_quality = float(bench["perf_per_90_last_5"].mean()) if len(bench) > 0 and "perf_per_90_last_5" in bench.columns else 0.0
        
        # 3. Key Starter Absence: drop from team's peak player to top starter
        regular_players = group[group["start_rate_last_5"] >= 0.5]
        peak_score = float(regular_players["perf_score_last_5"].max()) if len(regular_players) > 0 else float(group["perf_score_last_5"].max())
        top_starter_score = float(starters["perf_score_last_5"].max()) if len(starters) > 0 else peak_score
        star_absence = max(0.0, peak_score - top_starter_score)
        
        squad_metrics[m_id][f"{prefix}_starter_minutes_14d"] = starter_min_14
        squad_metrics[m_id][f"{prefix}_bench_quality"] = bench_quality
        squad_metrics[m_id][f"{prefix}_star_absence"] = star_absence

    # --------------------------------------------------------------------------
    # C. Assemble into Candidate Match Features DataFrame
    # --------------------------------------------------------------------------
    mf_base = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    
    cand_rows = []
    for _, row in mf_base.iterrows():
        m_id = row["match_id"]
        h_team = row["home_team_id"]
        a_team = row["away_team_id"]
        
        # Team rolling stats
        h_roll = team_rolling.get((m_id, h_team), {})
        a_roll = team_rolling.get((m_id, a_team), {})
        
        h_cf = h_roll.get("corners_for_l5", 26.5)
        a_cf = a_roll.get("corners_for_l5", 26.5)
        h_ca = h_roll.get("corners_against_l5", 26.5)
        a_ca = a_roll.get("corners_against_l5", 26.5)
        h_ff = h_roll.get("fouls_for_l5", 52.5)
        a_ff = a_roll.get("fouls_for_l5", 52.5)
        h_sot = h_roll.get("sot_for_l5", 22.5)
        a_sot = a_roll.get("sot_for_l5", 22.5)
        
        # Squad metrics
        sq = squad_metrics.get(m_id, {})
        h_fatigue = sq.get("home_starter_minutes_14d", 180.0)
        a_fatigue = sq.get("away_starter_minutes_14d", 180.0)
        h_bench = sq.get("home_bench_quality", 0.0)
        a_bench = sq.get("away_bench_quality", 0.0)
        h_absence = sq.get("home_star_absence", 0.0)
        a_absence = sq.get("away_star_absence", 0.0)
        
        # Shots for ratio
        h_shots = max(1.0, row["home_shots_for_last_5"])
        a_shots = max(1.0, row["away_shots_for_last_5"])
        
        cand = {
            "match_id": m_id,
            # 5B-1: Style & Tactical Matchups
            "corners_diff_last_5": round(h_cf - a_cf, 2),
            "set_piece_corner_edge_home": round(h_cf - a_ca, 2),
            "fouls_diff_last_5": round(h_ff - a_ff, 2),
            "sot_ratio_diff_last_5": round((h_sot / h_shots) - (a_sot / a_shots), 3),
            
            # 5B-2: Squad Depth & Fatigue Differentials
            "starter_fatigue_diff_14d": round(h_fatigue - a_fatigue, 1),
            "bench_quality_diff": round(h_bench - a_bench, 3),
            "star_absence_diff": round(h_absence - a_absence, 2),
            
            # 5B-3: Interaction & Non-Linear Terms
            "elo_x_rest_diff": round((row["elo_diff"] / 100.0) * (row["rest_days_diff"] / 7.0), 3),
            "home_venue_fortress": round(row["home_venue_points_last_5"] * row["home_venue_xg_diff_last_5"] / 15.0, 3),
            "attack_dominance_ratio": round((row["home_xg_for_last_5"] + 0.1) / (row["away_xg_against_last_5"] + 0.1), 3)
        }
        cand_rows.append(cand)
        
    cand_df = pd.DataFrame(cand_rows)
    print(f"  Successfully computed {cand_df.shape[1] - 1} candidate features for {len(cand_df)} matches.")
    return cand_df


# ==============================================================================
# 2. COLLINEARITY PRUNING & CORRELATION FILTERING (TASK 5B-4)
# ==============================================================================
def prune_collinear_features(
    cand_df: pd.DataFrame,
    mf_df: pd.DataFrame,
    threshold: float = 0.85
) -> Tuple[List[str], Dict[str, Any]]:
    """
    Computes Pearson correlation between all candidate features and baseline features.
    Prunes any candidate having |r| > threshold to prevent multicollinearity.
    """
    print("\n>>> 2. Collinearity Analysis & Pruning (|r| > 0.85 filter)...")
    merged = pd.merge(mf_df, cand_df, on="match_id")
    cand_cols = [c for c in cand_df.columns if c != "match_id"]
    base_cols = PRE_LINEUP_MATCH_FEATURES
    
    pruned_report = []
    retained_candidates = []
    
    for c_col in cand_cols:
        c_series = merged[c_col]
        max_r = 0.0
        max_col = None
        
        for b_col in base_cols:
            b_series = merged[b_col]
            r = abs(c_series.corr(b_series))
            if r > max_r:
                max_r = r
                max_col = b_col
                
        is_pruned = max_r > threshold
        pruned_report.append({
            "candidate": c_col,
            "max_correlated_feature": max_col,
            "max_abs_pearson_r": round(float(max_r), 3),
            "status": "PRUNED" if is_pruned else "RETAINED"
        })
        if not is_pruned:
            retained_candidates.append(c_col)
            
    print(f"  Collinearity Filter Result: {len(retained_candidates)} / {len(cand_cols)} features RETAINED.")
    for rep in pruned_report:
        tag = "[RETAINED]" if rep["status"] == "RETAINED" else "[PRUNED]  "
        print(f"    {tag} {rep['candidate']:<28} | Max r: {rep['max_abs_pearson_r']:.3f} vs {rep['max_correlated_feature']}")
        
    return retained_candidates, {"pruned_report": pruned_report}


# ==============================================================================
# 3. BENCHMARK SUITE: BASELINE VS ENRICHED (WITH REGULARIZATION MANDATE)
# ==============================================================================
def run_phase5b_benchmarks(
    mf_df: pd.DataFrame,
    cand_df: pd.DataFrame,
    selected_features: List[str]
) -> Dict[str, Any]:
    print("\n>>> 3. Running Walk-Forward Validation Benchmark across Models...")
    merged = pd.merge(mf_df, cand_df, on="match_id")
    
    base_features = PRE_LINEUP_MATCH_FEATURES
    enriched_features = base_features + selected_features
    print(f"  Baseline Feature Count: {len(base_features)}")
    print(f"  Enriched Feature Count: {len(enriched_features)} (+{len(selected_features)} new signals)")
    
    benchmark_results = {}
    
    # --------------------------------------------------------------------------
    # A. LightGBM: Default vs Regularized Mandate
    # --------------------------------------------------------------------------
    lgb_variants = [
        {
            "name": "LightGBM Baseline (47 Feats, Unregularized)",
            "features": base_features,
            "params": {"n_estimators": 100, "learning_rate": 0.03, "max_depth": 4, "num_leaves": 15, "subsample": 0.8, "colsample_bytree": 0.8, "random_state": 42, "verbosity": -1}
        },
        {
            "name": "LightGBM Enriched (No Regularization)",
            "features": enriched_features,
            "params": {"n_estimators": 100, "learning_rate": 0.03, "max_depth": 4, "num_leaves": 15, "subsample": 0.8, "colsample_bytree": 0.8, "random_state": 42, "verbosity": -1}
        },
        {
            "name": "LightGBM Enriched (Regularization Mandate: L1+L2, Depth=3, Colsample=0.7)",
            "features": enriched_features,
            "params": {"n_estimators": 100, "learning_rate": 0.03, "max_depth": 3, "num_leaves": 8, "subsample": 0.8, "colsample_bytree": 0.70, "reg_alpha": 1.0, "reg_lambda": 2.0, "min_child_samples": 25, "random_state": 42, "verbosity": -1}
        }
    ]
    
    benchmark_results["lightgbm"] = []
    
    for v in lgb_variants:
        fold_metrics = []
        feat_list = v["features"]
        
        for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
            X_tr = merged.loc[tr_idx, feat_list].values
            X_va = merged.loc[va_idx, feat_list].values
            y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            
            clf = LGBMClassifier(**v["params"])
            clf.fit(X_tr, y_tr)
            probs = clf.predict_proba(X_va)
            
            # Evaluate with standard argmax and optimal alpha=1.70 threshold
            m_std = evaluate_match_classification(y_va, probs)
            
            # Scaled alpha=1.70 decision
            scaled = probs.copy()
            scaled[:, 1] *= 1.70
            y_pred_thresh = np.argmax(scaled, axis=1)
            from sklearn.metrics import accuracy_score, f1_score
            acc_th = float(round(accuracy_score(y_va, y_pred_thresh) * 100.0, 2))
            f1_th = float(round(f1_score(y_va, y_pred_thresh, average="macro", zero_division=0) * 100.0, 2))
            d_rec = float(round(np.sum((y_va == 1) & (y_pred_thresh == 1)) / max(1, np.sum(y_va == 1)) * 100.0, 2))
            
            fold_metrics.append({
                "log_loss": m_std["log_loss"],
                "brier_score": m_std["brier_score"],
                "acc_std": m_std["accuracy_pct"],
                "macro_f1_std": m_std["macro_f1_pct"],
                "acc_thresholded": acc_th,
                "macro_f1_thresholded": f1_th,
                "draw_recall_thresholded": d_rec
            })
            
        agg = {
            "name": v["name"],
            "feat_count": len(feat_list),
            "wf_log_loss": round(float(np.mean([m["log_loss"] for m in fold_metrics])), 4),
            "wf_brier": round(float(np.mean([m["brier_score"] for m in fold_metrics])), 4),
            "wf_acc_std": round(float(np.mean([m["acc_std"] for m in fold_metrics])), 2),
            "wf_macro_f1_std": round(float(np.mean([m["macro_f1_std"] for m in fold_metrics])), 2),
            "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_metrics])), 2),
            "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_metrics])), 2),
            "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_metrics])), 2),
        }
        benchmark_results["lightgbm"].append(agg)
        print(f"  [LGBM] {agg['name']:<65} -> LogLoss: {agg['wf_log_loss']:.4f} | Acc(Thresh): {agg['wf_acc_thresholded']:.2f}% | Macro F1(Thresh): {agg['wf_macro_f1_thresholded']:.2f}% | Draw Rec: {agg['wf_draw_recall_thresholded']:.2f}%")

    # --------------------------------------------------------------------------
    # B. XGBoost Benchmark
    # --------------------------------------------------------------------------
    xgb_variants = [
        {
            "name": "XGBoost Baseline (47 Feats)",
            "features": base_features,
            "params": {"n_estimators": 100, "learning_rate": 0.03, "max_depth": 3, "subsample": 0.8, "colsample_bytree": 0.8, "random_state": 42, "verbosity": 0}
        },
        {
            "name": "XGBoost Enriched (Regularized Mandate: L1+L2, Depth=3, Colsample=0.7)",
            "features": enriched_features,
            "params": {"n_estimators": 100, "learning_rate": 0.03, "max_depth": 3, "subsample": 0.8, "colsample_bytree": 0.70, "reg_alpha": 1.0, "reg_lambda": 2.0, "random_state": 42, "verbosity": 0}
        }
    ]
    benchmark_results["xgboost"] = []
    for v in xgb_variants:
        fold_metrics = []
        feat_list = v["features"]
        for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
            X_tr = merged.loc[tr_idx, feat_list].values
            X_va = merged.loc[va_idx, feat_list].values
            y_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            
            clf = XGBClassifier(**v["params"])
            clf.fit(X_tr, y_tr)
            probs = clf.predict_proba(X_va)
            
            m_std = evaluate_match_classification(y_va, probs)
            scaled = probs.copy()
            scaled[:, 1] *= 1.70
            y_pred_th = np.argmax(scaled, axis=1)
            from sklearn.metrics import accuracy_score, f1_score
            acc_th = float(round(accuracy_score(y_va, y_pred_th) * 100.0, 2))
            f1_th = float(round(f1_score(y_va, y_pred_th, average="macro", zero_division=0) * 100.0, 2))
            d_rec = float(round(np.sum((y_va == 1) & (y_pred_th == 1)) / max(1, np.sum(y_va == 1)) * 100.0, 2))
            
            fold_metrics.append({
                "log_loss": m_std["log_loss"], "brier_score": m_std["brier_score"],
                "acc_std": m_std["accuracy_pct"], "macro_f1_std": m_std["macro_f1_pct"],
                "acc_thresholded": acc_th, "macro_f1_thresholded": f1_th, "draw_recall_thresholded": d_rec
            })
        agg = {
            "name": v["name"],
            "feat_count": len(feat_list),
            "wf_log_loss": round(float(np.mean([m["log_loss"] for m in fold_metrics])), 4),
            "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_metrics])), 2),
            "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_metrics])), 2),
            "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_metrics])), 2),
        }
        benchmark_results["xgboost"].append(agg)
        print(f"  [XGB]  {agg['name']:<65} -> LogLoss: {agg['wf_log_loss']:.4f} | Acc(Thresh): {agg['wf_acc_thresholded']:.2f}% | Macro F1(Thresh): {agg['wf_macro_f1_thresholded']:.2f}%")

    # --------------------------------------------------------------------------
    # C. MatchMLP (PyTorch Neural Net): Baseline vs Enriched
    # --------------------------------------------------------------------------
    mlp_variants = [
        {"name": "MatchMLP Baseline (47 Feats, Dropout 0.2, WD 1e-4)", "features": base_features, "dropout": 0.2},
        {"name": "MatchMLP Enriched (Regularized: Dropout 0.25, WD 1e-4)", "features": enriched_features, "dropout": 0.25}
    ]
    benchmark_results["match_mlp"] = []
    
    for v in mlp_variants:
        fold_metrics = []
        feat_list = v["features"]
        set_seed(42)
        
        for fold, tr_idx, va_idx, tr_seas, va_seas in get_match_walk_forward_splits(merged, feature_mode="pre_lineup"):
            X_tr_raw = merged.loc[tr_idx, feat_list].values
            X_va_raw = merged.loc[va_idx, feat_list].values
            y_res_tr = merged.loc[tr_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_tr = merged.loc[tr_idx, "goal_difference_label"].values
            y_res_va = merged.loc[va_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_va = merged.loc[va_idx, "goal_difference_label"].values
            
            scaler = StandardScaler()
            X_tr = scaler.fit_transform(X_tr_raw)
            X_va = scaler.transform(X_va_raw)
            
            ds_tr = MatchDataset(X_tr, y_res_tr, y_gd_tr)
            loader = DataLoader(ds_tr, batch_size=32, shuffle=True)
            
            model = MatchMLP(input_dim=len(feat_list), hidden_dims=[128, 64, 32], activation="gelu", norm_type="batchnorm", dropout=v["dropout"]).to(DEVICE)
            opt = optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
            sched = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=40)
            
            for epoch in range(40):
                train_match_epoch(model, loader, opt, nn.CrossEntropyLoss(), nn.HuberLoss(), sched, w_gd=0.25)
                
            m_std, _, probs, _ = eval_match(model, X_va, y_res_va, y_gd_va)
            
            scaled = probs.copy()
            scaled[:, 1] *= 1.70
            y_pred_th = np.argmax(scaled, axis=1)
            from sklearn.metrics import accuracy_score, f1_score
            acc_th = float(round(accuracy_score(y_res_va, y_pred_th) * 100.0, 2))
            f1_th = float(round(f1_score(y_res_va, y_pred_th, average="macro", zero_division=0) * 100.0, 2))
            d_rec = float(round(np.sum((y_res_va == 1) & (y_pred_th == 1)) / max(1, np.sum(y_res_va == 1)) * 100.0, 2))
            
            fold_metrics.append({
                "log_loss": m_std["log_loss"], "brier_score": m_std["brier_score"],
                "acc_std": m_std["accuracy_pct"], "macro_f1_std": m_std["macro_f1_pct"],
                "acc_thresholded": acc_th, "macro_f1_thresholded": f1_th, "draw_recall_thresholded": d_rec
            })
            
        agg = {
            "name": v["name"],
            "feat_count": len(feat_list),
            "wf_log_loss": round(float(np.mean([m["log_loss"] for m in fold_metrics])), 4),
            "wf_acc_thresholded": round(float(np.mean([m["acc_thresholded"] for m in fold_metrics])), 2),
            "wf_macro_f1_thresholded": round(float(np.mean([m["macro_f1_thresholded"] for m in fold_metrics])), 2),
            "wf_draw_recall_thresholded": round(float(np.mean([m["draw_recall_thresholded"] for m in fold_metrics])), 2),
        }
        benchmark_results["match_mlp"].append(agg)
        print(f"  [MLP]  {agg['name']:<65} -> LogLoss: {agg['wf_log_loss']:.4f} | Acc(Thresh): {agg['wf_acc_thresholded']:.2f}% | Macro F1(Thresh): {agg['wf_macro_f1_thresholded']:.2f}%")

    # --------------------------------------------------------------------------
    # D. Feature Importance (Tree Permutation / Split Importance)
    # --------------------------------------------------------------------------
    print("\n>>> 4. Computing Feature Importance for Enriched Set...")
    # Train final model on Fold 3 train (20-23)
    f3_tr = merged["season"].isin(["2020-2021", "2021-2022", "2022-2023"])
    X_f3 = merged.loc[f3_tr, enriched_features].values
    y_f3 = merged.loc[f3_tr, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
    
    lgb_fi = LGBMClassifier(n_estimators=100, learning_rate=0.03, max_depth=3, num_leaves=8, subsample=0.8, colsample_bytree=0.70, reg_alpha=1.0, reg_lambda=2.0, min_child_samples=25, random_state=42, verbosity=-1)
    lgb_fi.fit(X_f3, y_f3)
    
    fi_df = pd.DataFrame({
        "feature": enriched_features,
        "importance": lgb_fi.feature_importances_,
        "is_new_5b": [f in selected_features for f in enriched_features]
    }).sort_values(by="importance", ascending=False).reset_index(drop=True)
    
    print("\n  Top 15 Most Important Features in Enriched Model:")
    for idx, r in fi_df.head(15).iterrows():
        tag = "[NEW 5B]" if r["is_new_5b"] else "[BASE]  "
        print(f"    {idx+1:2d}. {tag} {r['feature']:<36} (Importance: {r['importance']})")
        
    benchmark_results["feature_importance"] = fi_df.to_dict(orient="records")
    return benchmark_results


def main():
    t_start = time.time()
    print("="*80)
    print("       STARTING PHASE 5B: FEATURE ENGINEERING & REGULARIZATION       ")
    print("="*80)
    print(f"Compute Device: {DEVICE}")
    
    # 1. Compute Candidates
    cand_df = compute_phase5b_candidate_features()
    mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    
    # 2. Collinearity Filtering
    retained_cols, prune_meta = prune_collinear_features(cand_df, mf_df, threshold=0.85)
    
    # 3. Run Benchmark
    benchmark_res = run_phase5b_benchmarks(mf_df, cand_df, retained_cols)
    
    # 4. Save Artifacts
    full_output = {
        "meta": {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "runtime_seconds": round(time.time() - t_start, 1),
            "retained_features": retained_cols,
            "pruned_features": [r["candidate"] for r in prune_meta["pruned_report"] if r["status"] == "PRUNED"]
        },
        "collinearity_report": prune_meta["pruned_report"],
        "benchmarks": benchmark_res
    }
    
    out_json = Path("experiments/phase5b_results.json")
    with open(out_json, "w") as f:
        json.dump(full_output, f, indent=2)
    print(f"\n[OK] Complete Phase 5B results saved to {out_json.resolve()} in {full_output['meta']['runtime_seconds']}s")

if __name__ == "__main__":
    main()
