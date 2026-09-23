"""
src/models/splits.py
=====================
Temporal Data Splits and Feature Set Definitions.

Defines three match feature sets (used by splits and MatchMLP):
  TEAM_ONLY_FEATURES          — 34 team-level rolling stats + Elo + schedule
  PRE_LINEUP_MATCH_FEATURES   — TEAM_ONLY + 18 Expected XI aggregations (47 total, T-24h)
  CONFIRMED_LINEUP_MATCH_FEATURES — TEAM_ONLY + 13 Confirmed XI aggregations (47 total, T-60min)

Time-Based Split Strategy (strict chronological, no shuffle):
  Train:    Seasons 2020/21, 2021/22, 2022/23, 2023/24 (1,520 matches)
  Val:      Season 2024/25                             (380 matches)
  Test:     Season 2025/26 (Held-out benchmark)        (380 matches)
  All-Dev:  Train + Val combined (2020/21–2024/25)      (1,900 matches)
  Live:     Season 2026/27                             (40 matches through Sept 14, 2026)

Walk-Forward Validation Folds (for hyperparameter search & meta-learning):
  Fold 1: Train → 2020/21            | Val → 2021/22
  Fold 2: Train → 2020/21-22         | Val → 2022/23
  Fold 3: Train → 2020/21-22-23      | Val → 2023/24
  Fold 4: Train → 2020/21-22-23-24   | Val → 2024/25
  Fold 5: Train → 2020/21-22-23-24-25| Val → 2025/26

Return signature for load_match_splits / load_player_splits:
  X_train, X_val, X_test, targets, feature_names, X_all_dev
"""

import pandas as pd
import numpy as np
from pathlib import Path
from src.utils.config import PROCESSED_DIR

LABEL_MAP_RESULT = {"H": 0, "D": 1, "A": 2}
LABEL_MAP_RESULT_REV = {0: "H", 1: "D", 2: "A"}

TEAM_ONLY_FEATURES = [
    "home_team_elo", "away_team_elo", "elo_diff",
    "home_points_last_5", "away_points_last_5", "points_diff_last_5",
    "home_goals_scored_last_5", "away_goals_scored_last_5",
    "home_goals_conceded_last_5", "away_goals_conceded_last_5",
    "home_xg_for_last_5", "away_xg_for_last_5",
    "home_xg_against_last_5", "away_xg_against_last_5",
    "xg_diff_form_last_5",
    "home_shots_for_last_5", "away_shots_for_last_5",
    "home_clean_sheets_last_5", "away_clean_sheets_last_5",
    "home_venue_points_last_5", "away_venue_points_last_5",
    "home_venue_xg_diff_last_5", "away_venue_xg_diff_last_5",
    "home_rest_days", "away_rest_days", "rest_days_diff",
    "home_matches_last_7_days", "away_matches_last_7_days",
    "home_matches_last_14_days", "away_matches_last_14_days",
    "weather_temp_c", "weather_rain", "weather_wind_kmh", "matchweek"
]

PRE_LINEUP_LINEUP_FEATURES = [
    "home_expected_attack_score", "away_expected_attack_score",
    "home_expected_defense_score", "away_expected_defense_score",
    "home_expected_creativity_score", "away_expected_creativity_score",
    "home_expected_set_piece_score", "away_expected_set_piece_score",
    "home_starter_availability_pct", "away_starter_availability_pct", "starter_availability_diff",
    "home_squad_rotation_score", "away_squad_rotation_score",
    "expected_attack_vs_defense_home_edge", "expected_attack_vs_defense_away_edge",
    "expected_attack_vs_defense_ratio_home", "expected_attack_vs_defense_ratio_away",
    "expected_creativity_clash_diff"
]

CONFIRMED_LINEUP_LINEUP_FEATURES = [
    "home_confirmed_attack_score", "away_confirmed_attack_score",
    "home_confirmed_defense_score", "away_confirmed_defense_score",
    "home_confirmed_creativity_score", "away_confirmed_creativity_score",
    "home_confirmed_set_piece_score", "away_confirmed_set_piece_score",
    "confirmed_attack_vs_defense_home_edge", "confirmed_attack_vs_defense_away_edge",
    "confirmed_attack_vs_defense_ratio_home", "confirmed_attack_vs_defense_ratio_away",
    "confirmed_creativity_clash_diff"
]

TACTICAL_DEPTH_FEATURES = [
    "corners_diff_last_5",
    "set_piece_corner_edge_home",
    "fouls_diff_last_5",
    "sot_ratio_diff_last_5",
    "starter_fatigue_diff_14d",
    "bench_quality_diff",
    "star_absence_diff",
    "elo_x_rest_diff",
    "attack_dominance_ratio"
]

SPATIAL_TACTICAL_FEATURES = [
    "tactical_transition_pace_diff",
    "defensive_compactness_home",
    "defensive_compactness_away",
    "high_speed_running_diff",
    "late_game_intensity_ratio",
    "shot_box_congestion_edge"
]

PRE_LINEUP_MATCH_FEATURES = TEAM_ONLY_FEATURES + PRE_LINEUP_LINEUP_FEATURES + TACTICAL_DEPTH_FEATURES
CONFIRMED_LINEUP_MATCH_FEATURES = TEAM_ONLY_FEATURES + CONFIRMED_LINEUP_LINEUP_FEATURES + TACTICAL_DEPTH_FEATURES
ENRICHED_PRE_LINEUP_MATCH_FEATURES = PRE_LINEUP_MATCH_FEATURES + SPATIAL_TACTICAL_FEATURES
ENRICHED_CONFIRMED_LINEUP_MATCH_FEATURES = CONFIRMED_LINEUP_MATCH_FEATURES + SPATIAL_TACTICAL_FEATURES
COMBINED_MATCH_FEATURES = PRE_LINEUP_MATCH_FEATURES # default is pre-lineup T-24h

PLAYER_NUMERICAL_FEATURES = [
    "minutes_last_1", "minutes_last_3", "minutes_last_5",
    "starts_last_5", "start_rate_last_5", "avg_minutes_last_5",
    "goals_last_5", "assists_last_5", "goal_involvements_last_5",
    "xg_last_5", "xa_last_5", "shots_last_5", "shots_on_target_last_5",
    "key_passes_last_5", "clean_sheets_last_5", "cards_last_5",
    "perf_score_last_1", "perf_score_last_3", "perf_score_last_5",
    "xg_per_90_last_5", "xa_per_90_last_5", "shots_per_90_last_5",
    "key_passes_per_90_last_5", "perf_per_90_last_5",
    "schedule_adjusted_xg_last_5", "schedule_adjusted_perf_last_5",
    "opp_team_elo", "opp_defense_xga_last_5", "opp_attack_xg_last_5",
    "days_since_last_match", "minutes_last_7_days", "minutes_last_14_days",
    "role_adjusted_perf_last_5", "role_adjusted_xg_last_5",
    "height_cm", "age", "is_home",
    "is_penalty_taker", "is_freekick_taker", "is_corner_taker"
]

PLAYER_CATEGORICAL_FEATURES = [
    "role_group", "position_group", "preferred_foot"
]

def get_match_walk_forward_splits(mf_df: pd.DataFrame, feature_mode: str = "pre_lineup"):
    """
    Returns expanding-window walk-forward validation splits across seasons:
    Fold 1: Train 2020/21 -> Val 2021/22
    Fold 2: Train 2020-22 -> Val 2022/23
    Fold 3: Train 2020-23 -> Val 2023/24
    Fold 4: Train 2020-24 -> Val 2024/25
    Fold 5: Train 2020-25 -> Val 2025/26
    """
    features = (
        PRE_LINEUP_MATCH_FEATURES if feature_mode == "pre_lineup"
        else (CONFIRMED_LINEUP_MATCH_FEATURES if feature_mode == "confirmed_lineup" else TEAM_ONLY_FEATURES)
    )
    
    folds = [
        (["2020-2021"], ["2021-2022"]),
        (["2020-2021", "2021-2022"], ["2022-2023"]),
        (["2020-2021", "2021-2022", "2022-2023"], ["2023-2024"]),
        (["2020-2021", "2021-2022", "2022-2023", "2023-2024"], ["2024-2025"]),
        (["2020-2021", "2021-2022", "2022-2023", "2023-2024", "2024-2025"], ["2025-2026"]),
    ]
    
    for fold_idx, (train_seasons, val_seasons) in enumerate(folds):
        train_idx = mf_df[mf_df["season"].isin(train_seasons)].index.values
        val_idx = mf_df[mf_df["season"].isin(val_seasons)].index.values
        yield fold_idx + 1, train_idx, val_idx, train_seasons, val_seasons

def get_player_walk_forward_splits(pf_df: pd.DataFrame):
    """
    Returns expanding-window walk-forward validation splits for player logs.
    """
    folds = [
        (["2020-2021"], ["2021-2022"]),
        (["2020-2021", "2021-2022"], ["2022-2023"]),
        (["2020-2021", "2021-2022", "2022-2023"], ["2023-2024"])
    ]
    for fold_idx, (train_seasons, val_seasons) in enumerate(folds):
        train_idx = pf_df[pf_df["season"].isin(train_seasons)].index.values
        val_idx = pf_df[pf_df["season"].isin(val_seasons)].index.values
        yield fold_idx + 1, train_idx, val_idx, train_seasons, val_seasons

def load_match_splits(feature_set: str = "pre_lineup"):
    """
    Returns time-based train, val, and test splits for match models.
    feature_set: 'pre_lineup' (T-24h), 'confirmed_lineup' (T-60min), or 'team_only'
    """
    mf = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    
    if feature_set == "enriched_pre_lineup":
        features = ENRICHED_PRE_LINEUP_MATCH_FEATURES
    elif feature_set == "enriched_confirmed_lineup":
        features = ENRICHED_CONFIRMED_LINEUP_MATCH_FEATURES
    elif feature_set == "pre_lineup" or feature_set == "combined":
        features = PRE_LINEUP_MATCH_FEATURES
    elif feature_set == "confirmed_lineup":
        features = CONFIRMED_LINEUP_MATCH_FEATURES
    else:
        features = TEAM_ONLY_FEATURES
    
    train_mask = mf["season"].isin(["2020-2021", "2021-2022", "2022-2023", "2023-2024"])
    val_mask = mf["season"] == "2024-2025"
    test_mask = mf["season"] == "2025-2026"
    all_dev_mask = mf["season"].isin(["2020-2021", "2021-2022", "2022-2023", "2023-2024", "2024-2025"])
    
    train_df = mf[train_mask].copy()
    val_df = mf[val_mask].copy()
    test_df = mf[test_mask].copy()
    all_dev_df = mf[all_dev_mask].copy()
    
    X_train = train_df[features].copy()
    X_val = val_df[features].copy()
    X_test = test_df[features].copy()
    X_all_dev = all_dev_df[features].copy()
    
    targets = {
        "train": {
            "result": train_df["result_label"].map(LABEL_MAP_RESULT).values,
            "goal_diff": train_df["goal_difference_label"].values,
            "total_goals": train_df["total_goals_label"].values,
            "over_2_5": train_df["over_2_5_label"].values,
            "odds_probs": train_df[["implied_home_prob", "implied_draw_prob", "implied_away_prob"]].values,
            "df": train_df
        },
        "val": {
            "result": val_df["result_label"].map(LABEL_MAP_RESULT).values,
            "goal_diff": val_df["goal_difference_label"].values,
            "total_goals": val_df["total_goals_label"].values,
            "over_2_5": val_df["over_2_5_label"].values,
            "odds_probs": val_df[["implied_home_prob", "implied_draw_prob", "implied_away_prob"]].values,
            "df": val_df
        },
        "all_dev": {
            "result": all_dev_df["result_label"].map(LABEL_MAP_RESULT).values,
            "goal_diff": all_dev_df["goal_difference_label"].values,
            "total_goals": all_dev_df["total_goals_label"].values,
            "over_2_5": all_dev_df["over_2_5_label"].values,
            "odds_probs": all_dev_df[["implied_home_prob", "implied_draw_prob", "implied_away_prob"]].values,
            "df": all_dev_df
        },
        "test": {
            "result": test_df["result_label"].map(LABEL_MAP_RESULT).values,
            "goal_diff": test_df["goal_difference_label"].values,
            "total_goals": test_df["total_goals_label"].values,
            "over_2_5": test_df["over_2_5_label"].values,
            "odds_probs": test_df[["implied_home_prob", "implied_draw_prob", "implied_away_prob"]].values,
            "df": test_df
        }
    }
    
    return X_train, X_val, X_test, targets, features, X_all_dev

def load_player_splits():
    """
    Returns time-based train, val, and test splits for player models.
    """
    pf = pd.read_csv(PROCESSED_DIR / "player_features.csv")
    
    # One-hot encode categorical features cleanly across the dataset
    cat_encoded = pd.get_dummies(pf[PLAYER_CATEGORICAL_FEATURES], drop_first=True, dtype=float)
    X_full = pd.concat([pf[PLAYER_NUMERICAL_FEATURES], cat_encoded], axis=1)
    
    feature_names = X_full.columns.tolist()
    
    train_mask = pf["season"].isin(["2020-2021", "2021-2022", "2022-2023"])
    val_mask = pf["season"] == "2023-2024"
    test_mask = pf["season"] == "2024-2025"
    all_dev_mask = pf["season"].isin(["2020-2021", "2021-2022", "2022-2023", "2023-2024"])
    
    train_df = pf[train_mask].copy()
    val_df = pf[val_mask].copy()
    test_df = pf[test_mask].copy()
    all_dev_df = pf[all_dev_mask].copy()
    
    X_train = X_full[train_mask].copy()
    X_val = X_full[val_mask].copy()
    X_test = X_full[test_mask].copy()
    X_all_dev = X_full[all_dev_mask].copy()
    
    targets = {
        "train": {
            "performance": train_df["performance_label"].values,
            "minutes": train_df["minutes_label"].values,
            "plays": train_df["plays_label"].astype(int).values,
            "goal_involvement": train_df["goal_involvement_label"].astype(int).values,
            "high_perf": train_df["high_performance_label"].astype(int).values,
            "df": train_df
        },
        "val": {
            "performance": val_df["performance_label"].values,
            "minutes": val_df["minutes_label"].values,
            "plays": val_df["plays_label"].astype(int).values,
            "goal_involvement": val_df["goal_involvement_label"].astype(int).values,
            "high_perf": val_df["high_performance_label"].astype(int).values,
            "df": val_df
        },
        "all_dev": {
            "performance": all_dev_df["performance_label"].values,
            "minutes": all_dev_df["minutes_label"].values,
            "plays": all_dev_df["plays_label"].astype(int).values,
            "goal_involvement": all_dev_df["goal_involvement_label"].astype(int).values,
            "high_perf": all_dev_df["high_performance_label"].astype(int).values,
            "df": all_dev_df
        },
        "test": {
            "performance": test_df["performance_label"].values,
            "minutes": test_df["minutes_label"].values,
            "plays": test_df["plays_label"].astype(int).values,
            "goal_involvement": test_df["goal_involvement_label"].astype(int).values,
            "high_perf": test_df["high_performance_label"].astype(int).values,
            "df": test_df
        }
    }
    
    return X_train, X_val, X_test, targets, feature_names, X_all_dev
