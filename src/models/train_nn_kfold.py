import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
import time

from src.models.splits import (
    load_match_splits, load_player_splits,
    get_match_walk_forward_splits, get_player_walk_forward_splits,
    PRE_LINEUP_MATCH_FEATURES, CONFIRMED_LINEUP_MATCH_FEATURES, TEAM_ONLY_FEATURES
)
from src.models.metrics import evaluate_match_classification, evaluate_regression, evaluate_player_performance
from src.models.neural_net import MatchDataset, PlayerDataset, MatchMLP, PlayerMLP

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def train_match_epoch(model, loader, optimizer, criterion_ce, criterion_huber, scheduler=None):
    model.train()
    total_loss = 0.0
    for X_b, y_res_b, y_gd_b in loader:
        X_b = X_b.to(DEVICE)
        y_res_b = y_res_b.to(DEVICE)
        y_gd_b = y_gd_b.to(DEVICE)
        
        optimizer.zero_grad()
        logits, pred_gd = model(X_b)
        
        loss_ce = criterion_ce(logits, y_res_b)
        loss_gd = criterion_huber(pred_gd, y_gd_b)
        loss = loss_ce + 0.25 * loss_gd
        
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        total_loss += loss.item()
        
    if scheduler is not None:
        scheduler.step()
    return total_loss / max(1, len(loader))

def eval_match(model, X_arr, y_res_arr, y_gd_arr):
    model.eval()
    with torch.no_grad():
        X_t = torch.tensor(X_arr, dtype=torch.float32).to(DEVICE)
        logits, pred_gd = model(X_t)
        probs = torch.softmax(logits, dim=-1).cpu().numpy()
        pred_gd_np = pred_gd.squeeze(1).cpu().numpy()
        
    m_cls = evaluate_match_classification(y_res_arr, probs)
    m_reg = evaluate_regression(y_gd_arr, pred_gd_np)
    return m_cls, m_reg, probs

def walk_forward_validate_match_mlp(configs, mf_df, feature_mode="pre_lineup", epochs=40, batch_size=32):
    """
    Executes Expanding Window Walk-Forward Time Validation across seasons:
    Fold 1: Train 20/21 -> Val 21/22
    Fold 2: Train 20-22 -> Val 22/23
    Fold 3: Train 20-23 -> Val 23/24
    """
    features = (
        PRE_LINEUP_MATCH_FEATURES if feature_mode == "pre_lineup"
        else (CONFIRMED_LINEUP_MATCH_FEATURES if feature_mode == "confirmed_lineup" else TEAM_ONLY_FEATURES)
    )
    print(f"\n>>> Running Walk-Forward Time Validation for MatchMLP ({feature_mode.upper()}) across {len(configs)} configurations...")
    
    config_results = []
    criterion_ce = nn.CrossEntropyLoss()
    criterion_huber = nn.HuberLoss(delta=1.0)
    
    for cfg_idx, cfg in enumerate(configs):
        val_losses, val_accs, val_briers = [], [], []
        t0 = time.time()
        
        for fold, train_idx, val_idx, tr_seasons, va_seasons in get_match_walk_forward_splits(mf_df, feature_mode=feature_mode):
            X_tr_raw = mf_df.loc[train_idx, features].values
            X_va_raw = mf_df.loc[val_idx, features].values
            
            y_res_tr = mf_df.loc[train_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_tr = mf_df.loc[train_idx, "goal_difference_label"].values
            
            y_res_va = mf_df.loc[val_idx, "result_label"].map({"H": 0, "D": 1, "A": 2}).values
            y_gd_va = mf_df.loc[val_idx, "goal_difference_label"].values
            
            scaler = StandardScaler()
            X_tr = scaler.fit_transform(X_tr_raw)
            X_va = scaler.transform(X_va_raw)
            
            train_ds = MatchDataset(X_tr, y_res_tr, y_gd_tr)
            train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
            
            model = MatchMLP(
                input_dim=len(features),
                hidden_dims=cfg["hidden_dims"],
                activation=cfg["activation"],
                norm_type=cfg["norm_type"],
                dropout=cfg["dropout"]
            ).to(DEVICE)
            
            optimizer = optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
            scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
            
            for epoch in range(epochs):
                train_match_epoch(model, train_loader, optimizer, criterion_ce, criterion_huber, scheduler)
                
            m_cls, m_reg, _ = eval_match(model, X_va, y_res_va, y_gd_va)
            val_losses.append(m_cls["log_loss"])
            val_briers.append(m_cls["brier_score"])
            val_accs.append(m_cls["accuracy_pct"])
            
        elapsed = round(time.time() - t0, 1)
        mean_ll = float(np.mean(val_losses))
        mean_br = float(np.mean(val_briers))
        mean_acc = float(np.mean(val_accs))
        
        cfg_summary = {
            "config_id": cfg_idx + 1,
            "hidden_dims": str(cfg["hidden_dims"]),
            "activation": cfg["activation"],
            "norm_type": cfg["norm_type"],
            "dropout": cfg["dropout"],
            "wf_log_loss": round(mean_ll, 4),
            "wf_brier": round(mean_br, 4),
            "wf_accuracy_pct": round(mean_acc, 2),
            "time_seconds": elapsed,
            "raw_cfg": cfg
        }
        config_results.append(cfg_summary)
        print(f"  Config {cfg_idx+1:2d} | {str(cfg['hidden_dims']):<16} | Act: {cfg['activation'].upper():<8} | Norm: {cfg['norm_type']:<9} | Drop: {cfg['dropout']} | WF LogLoss: {mean_ll:.4f} | Brier: {mean_br:.4f} | Acc: {mean_acc:.1f}% ({elapsed}s)")
        
    return pd.DataFrame(config_results).sort_values(by="wf_log_loss")

def walk_forward_validate_player_mlp(configs, pf_df, epochs=25, batch_size=256):
    """
    Executes Expanding Window Walk-Forward Time Validation across seasons for PlayerMLP.
    """
    print(f"\n>>> Running Walk-Forward Time Validation for PlayerMLP across {len(configs)} configurations...")
    
    # Encode categorical columns globally
    cat_encoded = pd.get_dummies(pf_df[["role_group", "position_group", "preferred_foot"]], drop_first=True, dtype=float)
    from src.models.splits import PLAYER_NUMERICAL_FEATURES
    X_full = pd.concat([pf_df[PLAYER_NUMERICAL_FEATURES], cat_encoded], axis=1)
    
    config_results = []
    criterion_huber = nn.HuberLoss(delta=1.0)
    criterion_bce = nn.BCEWithLogitsLoss()
    
    for cfg_idx, cfg in enumerate(configs):
        val_maes, val_spearmans, val_top5s = [], [], []
        t0 = time.time()
        
        for fold, train_idx, val_idx, tr_seasons, va_seasons in get_player_walk_forward_splits(pf_df):
            X_tr_raw = X_full.iloc[train_idx].values
            X_va_raw = X_full.iloc[val_idx].values
            
            y_perf_tr = pf_df.iloc[train_idx]["performance_label"].values
            y_min_tr = pf_df.iloc[train_idx]["minutes_label"].values
            y_gi_tr = pf_df.iloc[train_idx]["goal_involvement_label"].astype(int).values
            
            y_perf_va = pf_df.iloc[val_idx]["performance_label"].values
            y_min_va = pf_df.iloc[val_idx]["minutes_label"].values
            
            scaler = StandardScaler()
            X_tr = scaler.fit_transform(X_tr_raw)
            X_va = scaler.transform(X_va_raw)
            
            train_ds = PlayerDataset(X_tr, y_perf_tr, y_min_tr, y_gi_tr)
            train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
            
            model = PlayerMLP(
                input_dim=X_full.shape[1],
                hidden_dims=cfg["hidden_dims"],
                activation=cfg["activation"],
                norm_type=cfg["norm_type"],
                dropout=cfg["dropout"]
            ).to(DEVICE)
            
            optimizer = optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
            scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
            
            model.train()
            for epoch in range(epochs):
                for X_b, y_p_b, y_m_b, y_g_b in train_loader:
                    X_b, y_p_b, y_m_b, y_g_b = X_b.to(DEVICE), y_p_b.to(DEVICE), y_m_b.to(DEVICE), y_g_b.to(DEVICE)
                    optimizer.zero_grad()
                    p_perf, p_min, p_gi = model(X_b)
                    loss = criterion_huber(p_perf, y_p_b) + 0.05 * criterion_huber(p_min, y_m_b) + 0.3 * criterion_bce(p_gi, y_g_b)
                    loss.backward()
                    nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                    optimizer.step()
                scheduler.step()
                
            model.eval()
            with torch.no_grad():
                p_perf, p_min, _ = model(torch.tensor(X_va, dtype=torch.float32).to(DEVICE))
                pred_perf_va = p_perf.squeeze(1).cpu().numpy()
                pred_min_va = p_min.squeeze(1).cpu().numpy()
                
            m_perf = evaluate_player_performance(y_perf_va, pred_perf_va, pf_df.iloc[val_idx])
            val_maes.append(m_perf["mae"])
            val_spearmans.append(m_perf["spearman_r"])
            val_top5s.append(m_perf["top_5_precision_pct"])
            
        elapsed = round(time.time() - t0, 1)
        mean_mae = float(np.mean(val_maes))
        mean_sp = float(np.mean(val_spearmans))
        mean_top5 = float(np.mean(val_top5s))
        
        cfg_summary = {
            "config_id": cfg_idx + 1,
            "hidden_dims": str(cfg["hidden_dims"]),
            "activation": cfg["activation"],
            "norm_type": cfg["norm_type"],
            "dropout": cfg["dropout"],
            "wf_mae": round(mean_mae, 3),
            "wf_spearman_r": round(mean_sp, 3),
            "wf_top5_precision": round(mean_top5, 2),
            "time_seconds": elapsed,
            "raw_cfg": cfg
        }
        config_results.append(cfg_summary)
        print(f"  Config {cfg_idx+1:2d} | {str(cfg['hidden_dims']):<16} | Act: {cfg['activation'].upper():<8} | Norm: {cfg['norm_type']:<9} | Drop: {cfg['dropout']} | WF MAE: {mean_mae:.3f} | Spearman r: {mean_sp:.3f} | Top5: {mean_top5:.1f}% ({elapsed}s)")
        
    return pd.DataFrame(config_results).sort_values(by="wf_mae")

def run_nn_pipeline():
    print("=" * 65)
    print("   DUAL-MLP NEURAL NETWORK WALK-FORWARD OPTIMIZATION PIPELINE    ")
    print("=" * 65)
    print(f"PyTorch Compute Device: {DEVICE}")
    if torch.cuda.is_available():
        print(f"GPU Hardware: {torch.cuda.get_device_name(0)}")

    from src.utils.config import PROCESSED_DIR
    mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    pf_df = pd.read_csv(PROCESSED_DIR / "player_features.csv")

    match_configs = [
        {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "relu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "silu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "leakyrelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "layernorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.1, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.3, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [256, 128, 64], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [64, 32, 16], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.1, "lr": 1e-3, "weight_decay": 1e-4},
    ]

    player_configs = [
        {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "relu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "silu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "leakyrelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [128, 64, 32], "activation": "gelu", "norm_type": "layernorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
        {"hidden_dims": [256, 128, 64], "activation": "gelu", "norm_type": "batchnorm", "dropout": 0.2, "lr": 1e-3, "weight_decay": 1e-4},
    ]

    # Run Walk-Forward Validation Searches
    df_match_cv_pre = walk_forward_validate_match_mlp(match_configs, mf_df, feature_mode="pre_lineup", epochs=40)
    df_match_cv_conf = walk_forward_validate_match_mlp(match_configs, mf_df, feature_mode="confirmed_lineup", epochs=40)
    df_player_cv = walk_forward_validate_player_mlp(player_configs, pf_df, epochs=25)

    best_match_pre_cfg = df_match_cv_pre.iloc[0]["raw_cfg"]
    best_match_conf_cfg = df_match_cv_conf.iloc[0]["raw_cfg"]
    best_player_cfg = df_player_cv.iloc[0]["raw_cfg"]

    print("\n" + "=" * 80)
    print("          BEST WALK-FORWARD NEURAL NETWORK CONFIGURATIONS")
    print("=" * 80)
    print(f"MatchMLP (Pre-Lineup T-24h):  {best_match_pre_cfg['hidden_dims']} | {best_match_pre_cfg['activation'].upper()} | {best_match_pre_cfg['norm_type']} | Dropout: {best_match_pre_cfg['dropout']} | WF LogLoss: {df_match_cv_pre.iloc[0]['wf_log_loss']}")
    print(f"MatchMLP (Confirmed T-60min): {best_match_conf_cfg['hidden_dims']} | {best_match_conf_cfg['activation'].upper()} | {best_match_conf_cfg['norm_type']} | Dropout: {best_match_conf_cfg['dropout']} | WF LogLoss: {df_match_cv_conf.iloc[0]['wf_log_loss']}")
    print(f"PlayerMLP Best Config:        {best_player_cfg['hidden_dims']} | {best_player_cfg['activation'].upper()} | {best_player_cfg['norm_type']} | Dropout: {best_player_cfg['dropout']} | WF MAE: {df_player_cv.iloc[0]['wf_mae']}")

    # --------------------------------------------------------------------------
    # TRAIN ON ALL 4 DEVELOPMENT SEASONS (2020-2024 = 1,520 matches)
    # EVALUATE ON 2024/25 HOLDOUT TEST SET (380 matches)
    # --------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("     FINAL HOLDOUT TEST SET EVALUATION (2024/25 SEASON - 380 MATCHES)")
    print("=" * 80)
    
    # 1. Evaluate Pre-Lineup MatchMLP
    _, _, X_te_m_pre, targets_m_pre, features_m_pre, X_all_dev_m_pre = load_match_splits(feature_set="pre_lineup")
    scaler_m_pre = StandardScaler()
    X_tr_sc_pre = scaler_m_pre.fit_transform(X_all_dev_m_pre.values)
    X_te_sc_pre = scaler_m_pre.transform(X_te_m_pre.values)
    
    ds_tr_m_pre = MatchDataset(X_tr_sc_pre, targets_m_pre["all_dev"]["result"], targets_m_pre["all_dev"]["goal_diff"])
    loader_m_pre = DataLoader(ds_tr_m_pre, batch_size=32, shuffle=True)
    
    final_match_model_pre = MatchMLP(
        input_dim=X_tr_sc_pre.shape[1],
        hidden_dims=best_match_pre_cfg["hidden_dims"],
        activation=best_match_pre_cfg["activation"],
        norm_type=best_match_pre_cfg["norm_type"],
        dropout=best_match_pre_cfg["dropout"]
    ).to(DEVICE)
    
    opt_m_pre = optim.AdamW(final_match_model_pre.parameters(), lr=best_match_pre_cfg["lr"], weight_decay=best_match_pre_cfg["weight_decay"])
    sched_m_pre = optim.lr_scheduler.CosineAnnealingLR(opt_m_pre, T_max=45)
    for epoch in range(45):
        train_match_epoch(final_match_model_pre, loader_m_pre, opt_m_pre, nn.CrossEntropyLoss(), nn.HuberLoss(), sched_m_pre)
        
    test_cls_m_pre, test_reg_m_pre, _ = eval_match(final_match_model_pre, X_te_sc_pre, targets_m_pre["test"]["result"], targets_m_pre["test"]["goal_diff"])

    # 2. Evaluate Confirmed Lineup MatchMLP
    _, _, X_te_m_conf, targets_m_conf, features_m_conf, X_all_dev_m_conf = load_match_splits(feature_set="confirmed_lineup")
    scaler_m_conf = StandardScaler()
    X_tr_sc_conf = scaler_m_conf.fit_transform(X_all_dev_m_conf.values)
    X_te_sc_conf = scaler_m_conf.transform(X_te_m_conf.values)
    
    ds_tr_m_conf = MatchDataset(X_tr_sc_conf, targets_m_conf["all_dev"]["result"], targets_m_conf["all_dev"]["goal_diff"])
    loader_m_conf = DataLoader(ds_tr_m_conf, batch_size=32, shuffle=True)
    
    final_match_model_conf = MatchMLP(
        input_dim=X_tr_sc_conf.shape[1],
        hidden_dims=best_match_conf_cfg["hidden_dims"],
        activation=best_match_conf_cfg["activation"],
        norm_type=best_match_conf_cfg["norm_type"],
        dropout=best_match_conf_cfg["dropout"]
    ).to(DEVICE)
    
    opt_m_conf = optim.AdamW(final_match_model_conf.parameters(), lr=best_match_conf_cfg["lr"], weight_decay=best_match_conf_cfg["weight_decay"])
    sched_m_conf = optim.lr_scheduler.CosineAnnealingLR(opt_m_conf, T_max=45)
    for epoch in range(45):
        train_match_epoch(final_match_model_conf, loader_m_conf, opt_m_conf, nn.CrossEntropyLoss(), nn.HuberLoss(), sched_m_conf)
        
    test_cls_m_conf, test_reg_m_conf, _ = eval_match(final_match_model_conf, X_te_sc_conf, targets_m_conf["test"]["result"], targets_m_conf["test"]["goal_diff"])

    # 3. Evaluate PlayerMLP on 2024/25 Test Set
    _, _, X_te_p, targets_p, feature_names_p, X_all_dev_p = load_player_splits()
    scaler_p = StandardScaler()
    X_tr_p_sc = scaler_p.fit_transform(X_all_dev_p.values)
    X_te_p_sc = scaler_p.transform(X_te_p.values)
    
    ds_tr_p = PlayerDataset(X_tr_p_sc, targets_p["all_dev"]["performance"], targets_p["all_dev"]["minutes"], targets_p["all_dev"]["goal_involvement"])
    loader_p = DataLoader(ds_tr_p, batch_size=256, shuffle=True)
    
    final_player_model = PlayerMLP(
        input_dim=X_tr_p_sc.shape[1],
        hidden_dims=best_player_cfg["hidden_dims"],
        activation=best_player_cfg["activation"],
        norm_type=best_player_cfg["norm_type"],
        dropout=best_player_cfg["dropout"]
    ).to(DEVICE)
    
    opt_p = optim.AdamW(final_player_model.parameters(), lr=best_player_cfg["lr"], weight_decay=best_player_cfg["weight_decay"])
    sched_p = optim.lr_scheduler.CosineAnnealingLR(opt_p, T_max=35)
    
    final_player_model.train()
    crit_h = nn.HuberLoss(delta=1.0)
    crit_b = nn.BCEWithLogitsLoss()
    for epoch in range(35):
        for X_b, y_p_b, y_m_b, y_g_b in loader_p:
            X_b, y_p_b, y_m_b, y_g_b = X_b.to(DEVICE), y_p_b.to(DEVICE), y_m_b.to(DEVICE), y_g_b.to(DEVICE)
            opt_p.zero_grad()
            p_perf, p_min, p_gi = final_player_model(X_b)
            loss = crit_h(p_perf, y_p_b) + 0.05 * crit_h(p_min, y_m_b) + 0.3 * crit_b(p_gi, y_g_b)
            loss.backward()
            nn.utils.clip_grad_norm_(final_player_model.parameters(), max_norm=1.0)
            opt_p.step()
        sched_p.step()
        
    final_player_model.eval()
    with torch.no_grad():
        p_perf_te, p_min_te, _ = final_player_model(torch.tensor(X_te_p_sc, dtype=torch.float32).to(DEVICE))
        pred_perf_te = p_perf_te.squeeze(1).cpu().numpy()
        pred_min_te = p_min_te.squeeze(1).cpu().numpy()
        
    test_perf_p = evaluate_player_performance(targets_p["test"]["performance"], pred_perf_te, targets_p["test"]["df"])

    print("\n--- 1. MATCH OUTCOME (1X2) HOLDOUT BENCHMARK (2024/25 SEASON) ---")
    match_summary = pd.DataFrame([
        {"Model": "Majority Class Baseline", "Horizon": "Pre-Match", "Log Loss": 1.0789, "Brier Score": 0.6539, "Accuracy": "40.79%"},
        {"Model": "Dynamic Elo Gap Baseline", "Horizon": "Pre-Match", "Log Loss": 0.9939, "Brier Score": 0.5934, "Accuracy": "51.32%"},
        {"Model": "Bet365 Closing Odds", "Horizon": "Kickoff", "Log Loss": 0.9708, "Brier Score": 0.5787, "Accuracy": "53.95%"},
        {"Model": "MatchMLP (Pre-Lineup Expected XI)", "Horizon": "T-24h", "Log Loss": round(test_cls_m_pre["log_loss"], 4), "Brier Score": round(test_cls_m_pre["brier_score"], 4), "Accuracy": f"{test_cls_m_pre['accuracy_pct']:.2f}%"},
        {"Model": "MatchMLP (Confirmed Starting XI)", "Horizon": "T-60min", "Log Loss": round(test_cls_m_conf["log_loss"], 4), "Brier Score": round(test_cls_m_conf["brier_score"], 4), "Accuracy": f"{test_cls_m_conf['accuracy_pct']:.2f}%"},
    ])
    print(match_summary.to_string(index=False))

    print("\n--- 2. PLAYER PERFORMANCE SCORE HOLDOUT BENCHMARK (2024/25 SEASON) ---")
    player_summary = pd.DataFrame([
        {"Model": "Positional Group Average", "MAE": 1.366, "RMSE": 2.038, "Spearman r": -0.002, "Top-5 Precision": "27.05%"},
        {"Model": "Rolling 5-Match Average", "MAE": 1.318, "RMSE": 1.960, "Spearman r": 0.418, "Top-5 Precision": "40.37%"},
        {"Model": "Dual-MLP Player Neural Net", "MAE": round(test_perf_p["mae"], 3), "RMSE": round(test_perf_p["rmse"], 3), "Spearman r": round(test_perf_p["spearman_r"], 3), "Top-5 Precision": f"{test_perf_p['top_5_precision_pct']:.2f}%"},
    ])
    print(player_summary.to_string(index=False))

if __name__ == "__main__":
    run_nn_pipeline()
