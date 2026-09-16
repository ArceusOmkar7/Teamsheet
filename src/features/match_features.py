"""
src/features/match_features.py
================================
Dual-Mode Match Feature Matrix Engineering.

Assembles the final match-level feature matrix (1,900 rows × ~80 columns)
by merging Elo ratings, team rolling stats, lineup aggregations, odds, and labels.

Two prediction horizons are supported in the same output table:
  Pre-Lineup Mode (T-24h):
    Squad is unknown. Top-11 probable starters selected by start_rate_last_5.
    Produces: home_expected_attack_score, home_expected_defense_score,
              home_expected_creativity_score, home_expected_set_piece_score,
              home_starter_availability_pct, home_squad_rotation_score
              (and away_ equivalents + interaction columns)

  Confirmed Lineup Mode (T-60min):
    Official starting XI from match sheet (is_starter == 1).
    Produces: home_confirmed_attack_score, home_confirmed_defense_score,
              home_confirmed_creativity_score, home_confirmed_set_piece_score
              (and away_ equivalents + interaction columns)

Note: Backward-compat alias columns (home_attack_score, attack_vs_defense_home_edge,
etc.) are written as copies of the pre-lineup equivalents so older test assertions
continue to pass without data re-generation.
"""

import pandas as pd
import numpy as np

def compute_match_features(
    matches_df: pd.DataFrame,
    elo_df: pd.DataFrame,
    team_features_df: pd.DataFrame,
    player_features_df: pd.DataFrame,
    odds_df: pd.DataFrame,
    match_labels_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Assembles the dual-mode match feature matrix supporting both:
    1. Pre-Lineup Mode (T-24h): Expected XI aggregations weighted by historical start rates + availability.
    2. Confirmed Lineup Mode (T-60min): Confirmed starting XI aggregations when official team sheets are released.
    """
    print("=== Engineering Dual-Mode (Pre-Lineup & Confirmed Lineup) Match Feature Matrix ===")
    
    # 1. Base Match Metadata
    df = matches_df[[
        "match_id", "season", "matchweek", "date", "home_team_id", "away_team_id", "venue",
        "weather_temp_c", "weather_rain", "weather_wind_kmh"
    ]].copy()
    
    # 2. Join Pre-Match Elo Ratings
    elo_sub = elo_df[["match_id", "home_team_elo", "away_team_elo", "elo_diff"]].copy()
    df = pd.merge(df, elo_sub, on="match_id", how="left")
    
    # 3. Join Team Rolling Form (Home and Away)
    tf_home = team_features_df[team_features_df["is_home"] == 1].copy()
    tf_away = team_features_df[team_features_df["is_home"] == 0].copy()
    
    h_cols = {c: f"home_{c}" for c in tf_home.columns if c not in ["match_id", "team_id", "is_home"]}
    a_cols = {c: f"away_{c}" for c in tf_away.columns if c not in ["match_id", "team_id", "is_home"]}
    
    tf_home_renamed = tf_home.drop(columns=["team_id", "is_home"]).rename(columns=h_cols)
    tf_away_renamed = tf_away.drop(columns=["team_id", "is_home"]).rename(columns=a_cols)
    
    df = pd.merge(df, tf_home_renamed, on="match_id", how="left")
    df = pd.merge(df, tf_away_renamed, on="match_id", how="left")
    
    # 4. Form Differentials
    df["points_diff_last_5"] = round(df["home_points_last_5"] - df["away_points_last_5"], 2)
    df["xg_diff_form_last_5"] = round(df["home_xg_diff_last_5"] - df["away_xg_diff_last_5"], 3)
    df["rest_days_diff"] = df["home_rest_days"] - df["away_rest_days"]
    
    # 5. Dual-Mode Lineup Aggregations (Pre-Lineup Expected XI vs Confirmed Lineup XI)
    print("Aggregating Expected XI (T-24h) and Confirmed Lineup (T-60min) strength scores...")
    
    pf = player_features_df.copy()
    
    agg_records = {}
    for (m_id, is_h), group in pf.groupby(["match_id", "is_home"]):
        prefix = "home" if is_h == 1 else "away"
        if m_id not in agg_records:
            agg_records[m_id] = {}
            
        # ----------------------------------------------------------------------
        # A. PRE-LINEUP MODE (T-24h): Expected Starting XI weighted by start rates
        # ----------------------------------------------------------------------
        # Sort squad by historical start rate to identify top 11 probable starters
        expected_squad = group.sort_values(by=["start_rate_last_5", "perf_score_last_5"], ascending=False)
        expected_starters = expected_squad.head(11).copy()
        
        # Attackers (ST_CF, AM_WING)
        exp_attackers = expected_starters[expected_starters["role_group"].isin(["ST_CF", "AM_WING"])]
        # Defenders (GK, CB, FB_WB)
        exp_defenders = expected_starters[expected_starters["role_group"].isin(["GK", "CB", "FB_WB"])]
        # Midfielders (DM, CM, AM_WING)
        exp_midfielders = expected_starters[expected_starters["role_group"].isin(["DM", "CM", "AM_WING"])]
        
        # Expected scores
        if len(exp_attackers) > 0:
            exp_attack_score = round(float(exp_attackers["schedule_adjusted_xg_last_5"].sum() * 2.0 + exp_attackers["perf_per_90_last_5"].sum() * 0.5), 2)
        else:
            exp_attack_score = 1.50
            
        if len(exp_defenders) > 0:
            exp_defense_score = round(float(exp_defenders["clean_sheets_last_5"].sum() * 0.4 + exp_defenders["perf_per_90_last_5"].sum() * 0.5), 2)
            exp_avg_def_height = float(exp_defenders["height_cm"].mean()) if "height_cm" in exp_defenders.columns else 185.0
        else:
            exp_defense_score = 2.00
            exp_avg_def_height = 185.0
            
        if len(exp_midfielders) > 0:
            exp_creativity_score = round(float(exp_midfielders["key_passes_per_90_last_5"].sum() + exp_midfielders["xa_per_90_last_5"].sum() * 2.0), 2)
        else:
            exp_creativity_score = 1.00
            
        exp_has_pen = int(expected_starters["is_penalty_taker"].sum() > 0) if "is_penalty_taker" in expected_starters.columns else 0
        exp_has_cor = int(expected_starters["is_corner_taker"].sum() > 0) if "is_corner_taker" in expected_starters.columns else 0
        exp_set_piece_score = round((3.0 * exp_has_pen + 1.5 * exp_has_cor) * (exp_avg_def_height / 180.0), 2)
        
        # Availability and rotation metrics
        avg_start_rate_top11 = round(float(expected_starters["start_rate_last_5"].mean()), 2)
        squad_rotation_score = round(1.0 - avg_start_rate_top11, 2)
        
        agg_records[m_id][f"{prefix}_expected_attack_score"] = exp_attack_score
        agg_records[m_id][f"{prefix}_expected_defense_score"] = exp_defense_score
        agg_records[m_id][f"{prefix}_expected_creativity_score"] = exp_creativity_score
        agg_records[m_id][f"{prefix}_expected_set_piece_score"] = exp_set_piece_score
        agg_records[m_id][f"{prefix}_starter_availability_pct"] = avg_start_rate_top11
        agg_records[m_id][f"{prefix}_squad_rotation_score"] = squad_rotation_score
        
        # ----------------------------------------------------------------------
        # B. CONFIRMED LINEUP MODE (T-60min): Confirmed Starting XI from match sheet
        # ----------------------------------------------------------------------
        conf_starters = group[group["is_starter"] == 1]
        if len(conf_starters) == 0:
            conf_starters = expected_starters
            
        conf_attackers = conf_starters[conf_starters["confirmed_role_group"].isin(["ST_CF", "AM_WING"])]
        conf_defenders = conf_starters[conf_starters["confirmed_role_group"].isin(["GK", "CB", "FB_WB"])]
        conf_midfielders = conf_starters[conf_starters["confirmed_role_group"].isin(["DM", "CM", "AM_WING"])]
        
        if len(conf_attackers) > 0:
            conf_attack_score = round(float(conf_attackers["schedule_adjusted_xg_last_5"].sum() * 2.0 + conf_attackers["perf_per_90_last_5"].sum() * 0.5), 2)
        else:
            conf_attack_score = 1.50
            
        if len(conf_defenders) > 0:
            conf_defense_score = round(float(conf_defenders["clean_sheets_last_5"].sum() * 0.4 + conf_defenders["perf_per_90_last_5"].sum() * 0.5), 2)
            conf_avg_def_height = float(conf_defenders["height_cm"].mean()) if "height_cm" in conf_defenders.columns else 185.0
        else:
            conf_defense_score = 2.00
            conf_avg_def_height = 185.0
            
        if len(conf_midfielders) > 0:
            conf_creativity_score = round(float(conf_midfielders["key_passes_per_90_last_5"].sum() + conf_midfielders["xa_per_90_last_5"].sum() * 2.0), 2)
        else:
            conf_creativity_score = 1.00
            
        conf_has_pen = int(conf_starters["is_penalty_taker"].sum() > 0) if "is_penalty_taker" in conf_starters.columns else 0
        conf_has_cor = int(conf_starters["is_corner_taker"].sum() > 0) if "is_corner_taker" in conf_starters.columns else 0
        conf_set_piece_score = round((3.0 * conf_has_pen + 1.5 * conf_has_cor) * (conf_avg_def_height / 180.0), 2)
        
        agg_records[m_id][f"{prefix}_confirmed_attack_score"] = conf_attack_score
        agg_records[m_id][f"{prefix}_confirmed_defense_score"] = conf_defense_score
        agg_records[m_id][f"{prefix}_confirmed_creativity_score"] = conf_creativity_score
        agg_records[m_id][f"{prefix}_confirmed_set_piece_score"] = conf_set_piece_score

    agg_df = pd.DataFrame.from_dict(agg_records, orient="index").reset_index().rename(columns={"index": "match_id"})
    df = pd.merge(df, agg_df, on="match_id", how="left")
    
    # 6. Fill Missing Defaults & Compute Clash Interactions
    # Pre-Lineup Interactions
    df["expected_attack_vs_defense_home_edge"] = round(df["home_expected_attack_score"] - df["away_expected_defense_score"], 2)
    df["expected_attack_vs_defense_away_edge"] = round(df["away_expected_attack_score"] - df["home_expected_defense_score"], 2)
    df["expected_attack_vs_defense_ratio_home"] = round(df["home_expected_attack_score"] / np.maximum(0.5, df["away_expected_defense_score"]), 2)
    df["expected_attack_vs_defense_ratio_away"] = round(df["away_expected_attack_score"] / np.maximum(0.5, df["home_expected_defense_score"]), 2)
    df["expected_creativity_clash_diff"] = round(df["home_expected_creativity_score"] - df["away_expected_creativity_score"], 2)
    df["starter_availability_diff"] = round(df["home_starter_availability_pct"] - df["away_starter_availability_pct"], 2)
    
    # Confirmed Lineup Interactions
    df["confirmed_attack_vs_defense_home_edge"] = round(df["home_confirmed_attack_score"] - df["away_confirmed_defense_score"], 2)
    df["confirmed_attack_vs_defense_away_edge"] = round(df["away_confirmed_attack_score"] - df["home_confirmed_defense_score"], 2)
    df["confirmed_attack_vs_defense_ratio_home"] = round(df["home_confirmed_attack_score"] / np.maximum(0.5, df["away_confirmed_defense_score"]), 2)
    df["confirmed_attack_vs_defense_ratio_away"] = round(df["away_confirmed_attack_score"] / np.maximum(0.5, df["home_confirmed_defense_score"]), 2)
    df["confirmed_creativity_clash_diff"] = round(df["home_confirmed_creativity_score"] - df["away_confirmed_creativity_score"], 2)
    
    # Standard alias columns for backward compatibility (defaults to Pre-Lineup Expected XI)
    df["home_attack_score"] = df["home_expected_attack_score"]
    df["away_attack_score"] = df["away_expected_attack_score"]
    df["home_defense_score"] = df["home_expected_defense_score"]
    df["away_defense_score"] = df["away_expected_defense_score"]
    df["home_creativity_score"] = df["home_expected_creativity_score"]
    df["away_creativity_score"] = df["away_expected_creativity_score"]
    df["home_set_piece_score"] = df["home_expected_set_piece_score"]
    df["away_set_piece_score"] = df["away_expected_set_piece_score"]
    df["attack_vs_defense_home_edge"] = df["expected_attack_vs_defense_home_edge"]
    df["attack_vs_defense_away_edge"] = df["expected_attack_vs_defense_away_edge"]
    df["attack_vs_defense_ratio_home"] = df["expected_attack_vs_defense_ratio_home"]
    df["attack_vs_defense_ratio_away"] = df["expected_attack_vs_defense_ratio_away"]
    df["creativity_clash_diff"] = df["expected_creativity_clash_diff"]

    # 7. Merge Benchmark Market Odds
    if not odds_df.empty:
        odds_sub = odds_df[["match_id", "home_odds", "draw_odds", "away_odds", "implied_home_prob", "implied_draw_prob", "implied_away_prob"]].copy()
        df = pd.merge(df, odds_sub, on="match_id", how="left")
        
    # 8. Merge Ground Truth Match Labels
    if not match_labels_df.empty:
        labels_sub = match_labels_df[["match_id", "result_label", "goal_difference_label", "total_goals_label", "over_2_5_label"]].copy()
        df = pd.merge(df, labels_sub, on="match_id", how="left")

    print(f"Generated match_features.csv with shape {df.shape}")
    return df
