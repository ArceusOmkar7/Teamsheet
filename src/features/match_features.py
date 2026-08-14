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
    Assembles the master pre-match feature matrix across all 1,900 matches, combining
    dynamic Elo differentials, rolling team form, position-weighted Expected XI aggregations,
    non-linear matchup interactions, weather, and benchmark odds.
    """
    print("=== Engineering Match-Level Feature Matrix ===")
    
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
    
    # Rename columns for clear home/away distinction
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
    
    # 5. Position-Weighted Expected XI Lineup Aggregations (from player_features_df)
    print("Aggregating position-weighted Expected XI strength scores...")
    
    # Filter starters and compute weighted contributions
    # Group by (match_id, is_home)
    pf = player_features_df.copy()
    
    agg_records = {}
    for (m_id, is_h), group in pf.groupby(["match_id", "is_home"]):
        # Starters receive weight 1.0; bench players receive their start_rate
        # For training and backtesting, starting XI is known
        starters = group[group["is_starter"] == 1]
        if len(starters) == 0:
            starters = group.head(11) # fallback
            
        # Attackers & Wingers
        attackers = starters[starters["role_group"].isin(["ST_CF", "AM_WING"])]
        # Defenders & GK
        defenders = starters[starters["role_group"].isin(["GK", "CB", "FB_WB"])]
        # Midfielders
        midfielders = starters[starters["role_group"].isin(["DM", "CM", "AM_WING"])]
        
        # 1. Attack Score: sum of schedule-adjusted xG + attacking form
        if len(attackers) > 0:
            attack_score = round(float(attackers["schedule_adjusted_xg_last_5"].sum() * 2.0 + attackers["perf_per_90_last_5"].sum() * 0.5), 2)
        else:
            attack_score = 1.50
            
        # 2. Defense Score: clean sheets + defensive stability
        if len(defenders) > 0:
            defense_score = round(float(defenders["clean_sheets_last_5"].sum() * 0.4 + defenders["perf_per_90_last_5"].sum() * 0.5), 2)
            avg_def_height = float(defenders["height_cm"].mean()) if "height_cm" in defenders.columns else 185.0
        else:
            defense_score = 2.00
            avg_def_height = 185.0
            
        # 3. Midfield Creativity Score: key passes + xA
        if len(midfielders) > 0:
            creativity_score = round(float(midfielders["key_passes_per_90_last_5"].sum() + midfielders["xa_per_90_last_5"].sum() * 2.0), 2)
        else:
            creativity_score = 1.00
            
        # 4. Set Piece Threat
        has_pen = int(starters["is_penalty_taker"].sum() > 0) if "is_penalty_taker" in starters.columns else 0
        has_fk = int(starters["is_freekick_taker"].sum() > 0) if "is_freekick_taker" in starters.columns else 0
        has_cor = int(starters["is_corner_taker"].sum() > 0) if "is_corner_taker" in starters.columns else 0
        set_piece_score = round((3.0 * has_pen + 2.0 * has_fk + 1.5 * has_cor) * (avg_def_height / 180.0), 2)
        
        prefix = "home" if is_h == 1 else "away"
        if m_id not in agg_records:
            agg_records[m_id] = {}
        agg_records[m_id][f"{prefix}_attack_score"] = attack_score
        agg_records[m_id][f"{prefix}_defense_score"] = defense_score
        agg_records[m_id][f"{prefix}_creativity_score"] = creativity_score
        agg_records[m_id][f"{prefix}_set_piece_score"] = set_piece_score

    # Convert agg_records to DataFrame
    agg_df = pd.DataFrame.from_dict(agg_records, orient="index").reset_index().rename(columns={"index": "match_id"})
    
    df = pd.merge(df, agg_df, on="match_id", how="left")
    
    # Fill defaults if any missing
    df["home_attack_score"] = df["home_attack_score"].fillna(2.0)
    df["away_attack_score"] = df["away_attack_score"].fillna(1.5)
    df["home_defense_score"] = df["home_defense_score"].fillna(2.5)
    df["away_defense_score"] = df["away_defense_score"].fillna(2.0)
    df["home_creativity_score"] = df["home_creativity_score"].fillna(1.5)
    df["away_creativity_score"] = df["away_creativity_score"].fillna(1.2)
    df["home_set_piece_score"] = df["home_set_piece_score"].fillna(3.0)
    df["away_set_piece_score"] = df["away_set_piece_score"].fillna(3.0)
    
    # 6. Non-Linear Clash Interaction Features
    df["attack_vs_defense_home_edge"] = round(df["home_attack_score"] - df["away_defense_score"], 2)
    df["attack_vs_defense_away_edge"] = round(df["away_attack_score"] - df["home_defense_score"], 2)
    df["attack_vs_defense_ratio_home"] = round(df["home_attack_score"] / np.maximum(0.5, df["away_defense_score"]), 2)
    df["attack_vs_defense_ratio_away"] = round(df["away_attack_score"] / np.maximum(0.5, df["home_defense_score"]), 2)
    df["creativity_clash_diff"] = round(df["home_creativity_score"] - df["away_creativity_score"], 2)
    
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
