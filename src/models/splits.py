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

LINEUP_AGG_FEATURES = [
    "home_attack_score", "away_attack_score",
    "home_defense_score", "away_defense_score",
    "home_creativity_score", "away_creativity_score",
    "home_set_piece_score", "away_set_piece_score",
    "attack_vs_defense_home_edge", "attack_vs_defense_away_edge",
    "attack_vs_defense_ratio_home", "attack_vs_defense_ratio_away",
    "creativity_clash_diff"
]

COMBINED_MATCH_FEATURES = TEAM_ONLY_FEATURES + LINEUP_AGG_FEATURES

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

def load_match_splits(feature_set: str = "combined"):
    """
    Returns time-based train, val, and test splits for match models.
    feature_set: 'team_only' or 'combined'
    """
    mf = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    
    features = COMBINED_MATCH_FEATURES if feature_set == "combined" else TEAM_ONLY_FEATURES
    
    train_mask = mf["season"].isin(["2020-2021", "2021-2022", "2022-2023"])
    val_mask = mf["season"] == "2023-2024"
    test_mask = mf["season"] == "2024-2025"
    
    train_df = mf[train_mask].copy()
    val_df = mf[val_mask].copy()
    test_df = mf[test_mask].copy()
    
    X_train = train_df[features].copy()
    X_val = val_df[features].copy()
    X_test = test_df[features].copy()
    
    # Target dictionaries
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
        "test": {
            "result": test_df["result_label"].map(LABEL_MAP_RESULT).values,
            "goal_diff": test_df["goal_difference_label"].values,
            "total_goals": test_df["total_goals_label"].values,
            "over_2_5": test_df["over_2_5_label"].values,
            "odds_probs": test_df[["implied_home_prob", "implied_draw_prob", "implied_away_prob"]].values,
            "df": test_df
        }
    }
    
    return (X_train, X_val, X_test), targets, features

def load_player_splits():
    """
    Returns time-based train, val, and test splits for player models.
    """
    pf = pd.read_csv(PROCESSED_DIR / "player_features.csv")
    
    train_mask = pf["season"].isin(["2020-2021", "2021-2022", "2022-2023"])
    val_mask = pf["season"] == "2023-2024"
    test_mask = pf["season"] == "2024-2025"
    
    # Process categorical features with one-hot encoding
    encoded_df = pd.get_dummies(pf[PLAYER_CATEGORICAL_FEATURES], drop_first=False)
    encoded_cols = encoded_df.columns.tolist()
    
    all_feature_df = pd.concat([pf[PLAYER_NUMERICAL_FEATURES], encoded_df], axis=1)
    all_features = PLAYER_NUMERICAL_FEATURES + encoded_cols
    
    X_train = all_feature_df[train_mask].copy()
    X_val = all_feature_df[val_mask].copy()
    X_test = all_feature_df[test_mask].copy()
    
    train_df = pf[train_mask]
    val_df = pf[val_mask]
    test_df = pf[test_mask]
    
    targets = {
        "train": {
            "plays": train_df["plays_label"].values,
            "minutes": train_df["minutes_label"].values,
            "performance": train_df["performance_label"].values,
            "goal_involvement": train_df["goal_involvement_label"].values,
            "high_performance": train_df["high_performance_label"].values,
            "df": train_df
        },
        "val": {
            "plays": val_df["plays_label"].values,
            "minutes": val_df["minutes_label"].values,
            "performance": val_df["performance_label"].values,
            "goal_involvement": val_df["goal_involvement_label"].values,
            "high_performance": val_df["high_performance_label"].values,
            "df": val_df
        },
        "test": {
            "plays": test_df["plays_label"].values,
            "minutes": test_df["minutes_label"].values,
            "performance": test_df["performance_label"].values,
            "goal_involvement": test_df["goal_involvement_label"].values,
            "high_performance": test_df["high_performance_label"].values,
            "df": test_df
        }
    }
    
    return (X_train, X_val, X_test), targets, all_features
