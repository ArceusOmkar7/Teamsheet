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
from src.utils.config import RAW_FOOTBALL_DATA_DIR
from src.preprocessing.entity_resolver import resolve_team_id
from src.features.expected_xi import build_prematch_pool, select_expected_xi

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
    # Pre-lineup pool uses only appearances before the match date (#0006); confirmed mode below uses the real sheet.
    pool_groups = {k: g for k, g in build_prematch_pool(pf).groupby(["match_id", "is_home"])}
    empty_pool = pf.iloc[0:0]
    
    agg_records = {}
    for (m_id, is_h), group in pf.groupby(["match_id", "is_home"]):
        prefix = "home" if is_h == 1 else "away"
        if m_id not in agg_records:
            agg_records[m_id] = {}
            
        # ----------------------------------------------------------------------
        # A. PRE-LINEUP MODE (T-24h): Expected Starting XI weighted by start rates
        # ----------------------------------------------------------------------
        # Position-constrained XI (1 GK, >=3 defenders) from the pre-match pool
        expected_starters, _ = select_expected_xi(pool_groups.get((m_id, is_h), empty_pool))
        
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
    default_scores = {
        "home_expected_attack_score": 1.50, "away_expected_attack_score": 1.50,
        "home_expected_defense_score": 2.00, "away_expected_defense_score": 2.00,
        "home_expected_creativity_score": 1.00, "away_expected_creativity_score": 1.00,
        "home_expected_set_piece_score": 0.50, "away_expected_set_piece_score": 0.50,
        "home_starter_availability_pct": 0.95, "away_starter_availability_pct": 0.95,
        "home_squad_rotation_score": 0.15, "away_squad_rotation_score": 0.15,
        "home_confirmed_attack_score": 1.50, "away_confirmed_attack_score": 1.50,
        "home_confirmed_defense_score": 2.00, "away_confirmed_defense_score": 2.00,
        "home_confirmed_creativity_score": 1.00, "away_confirmed_creativity_score": 1.00,
        "home_confirmed_set_piece_score": 0.50, "away_confirmed_set_piece_score": 0.50
    }
    for col, def_val in default_scores.items():
        if col in df.columns:
            df[col] = df[col].fillna(def_val)
        else:
            df[col] = def_val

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

    # --------------------------------------------------------------------------
    # 7. Phase 5 Tactical, Fatigue, Squad Depth & Interaction Signals (9 features)
    # --------------------------------------------------------------------------
    print("Computing Phase 5 tactical matchups, squad depth, and fatigue differentials...")
    fb_path = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
    match_events_map = {}
    if fb_path.exists():
        try:
            fb_df = pd.read_csv(fb_path)
            fb_df["date_str"] = pd.to_datetime(fb_df["Date"], dayfirst=True, errors="coerce").dt.strftime("%Y-%m-%d")
            fb_df["h_code"] = [resolve_team_id(x) for x in fb_df["HomeTeam"]]
            fb_df["a_code"] = [resolve_team_id(x) for x in fb_df["AwayTeam"]]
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
        except Exception as e:
            print(f"Notice loading Football-Data event stats: {e}")

    team_events = []
    sorted_matches = matches_df.copy()
    sorted_matches["date_dt"] = pd.to_datetime(sorted_matches["date"])
    sorted_matches = sorted_matches.sort_values(by=["date_dt", "match_id"]).reset_index(drop=True)

    for _, row in sorted_matches.iterrows():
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
    
    # Compute rolling stats strictly on past matches (leak-free)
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

    # Squad depth, fatigue & star absence from player_features_df
    squad_metrics = {}
    if player_features_df is not None and not player_features_df.empty:
        for (m_id, is_h), group in pool_groups.items():
            prefix = "home" if is_h == 1 else "away"
            if m_id not in squad_metrics:
                squad_metrics[m_id] = {}
                
            starters, bench = select_expected_xi(group)
            bench = bench.head(7)
            
            starter_min_14 = float(starters["minutes_last_14_days"].mean()) if "minutes_last_14_days" in starters.columns else 180.0
            bench_quality = float(bench["perf_per_90_last_5"].mean()) if len(bench) > 0 and "perf_per_90_last_5" in bench.columns else 0.0
            
            regular_players = group[group["start_rate_last_5"] >= 0.5]
            peak_score = float(regular_players["perf_score_last_5"].max()) if len(regular_players) > 0 else float(group["perf_score_last_5"].max())
            top_starter_score = float(starters["perf_score_last_5"].max()) if len(starters) > 0 else peak_score
            star_absence = max(0.0, peak_score - top_starter_score)
            
            squad_metrics[m_id][f"{prefix}_starter_minutes_14d"] = starter_min_14
            squad_metrics[m_id][f"{prefix}_bench_quality"] = bench_quality
            squad_metrics[m_id][f"{prefix}_star_absence"] = star_absence

    c_diff = []
    sp_edge = []
    f_diff = []
    sot_ratio = []
    fatigue_diff = []
    bench_diff = []
    absence_diff = []
    elo_rest = []
    att_dom = []

    for _, row in df.iterrows():
        m_id = row["match_id"]
        h_team = row["home_team_id"]
        a_team = row["away_team_id"]
        
        h_roll = team_rolling.get((m_id, h_team), {})
        a_roll = team_rolling.get((m_id, a_team), {})
        h_cf = h_roll.get("corners_for_l5", 26.5)
        a_cf = a_roll.get("corners_for_l5", 26.5)
        a_ca = a_roll.get("corners_against_l5", 26.5)
        h_ff = h_roll.get("fouls_for_l5", 52.5)
        a_ff = a_roll.get("fouls_for_l5", 52.5)
        h_sot = h_roll.get("sot_for_l5", 22.5)
        a_sot = a_roll.get("sot_for_l5", 22.5)
        
        sq = squad_metrics.get(m_id, {})
        h_fatigue = sq.get("home_starter_minutes_14d", 180.0)
        a_fatigue = sq.get("away_starter_minutes_14d", 180.0)
        h_bench = sq.get("home_bench_quality", 0.0)
        a_bench = sq.get("away_bench_quality", 0.0)
        h_abs = sq.get("home_star_absence", 0.0)
        a_abs = sq.get("away_star_absence", 0.0)
        
        h_shots = max(1.0, row.get("home_shots_for_last_5", 12.5))
        a_shots = max(1.0, row.get("away_shots_for_last_5", 12.5))
        
        c_diff.append(round(h_cf - a_cf, 2))
        sp_edge.append(round(h_cf - a_ca, 2))
        f_diff.append(round(h_ff - a_ff, 2))
        sot_ratio.append(round((h_sot / h_shots) - (a_sot / a_shots), 3))
        fatigue_diff.append(round(h_fatigue - a_fatigue, 1))
        bench_diff.append(round(h_bench - a_bench, 3))
        absence_diff.append(round(h_abs - a_abs, 2))
        elo_rest.append(round((row["elo_diff"] / 100.0) * (row["rest_days_diff"] / 7.0), 3))
        att_dom.append(round((row["home_xg_for_last_5"] + 0.1) / (row["away_xg_against_last_5"] + 0.1), 3))

    df["corners_diff_last_5"] = c_diff
    df["set_piece_corner_edge_home"] = sp_edge
    df["fouls_diff_last_5"] = f_diff
    df["sot_ratio_diff_last_5"] = sot_ratio
    df["starter_fatigue_diff_14d"] = fatigue_diff
    df["bench_quality_diff"] = bench_diff
    df["star_absence_diff"] = absence_diff
    df["elo_x_rest_diff"] = elo_rest
    df["attack_dominance_ratio"] = att_dom

    # 8. Merge Benchmark Market Odds
    if not odds_df.empty:
        odds_sub = odds_df[["match_id", "home_odds", "draw_odds", "away_odds", "implied_home_prob", "implied_draw_prob", "implied_away_prob"]].copy()
        df = pd.merge(df, odds_sub, on="match_id", how="left")
        
    # 8. Merge Ground Truth Match Labels
    if not match_labels_df.empty:
        labels_sub = match_labels_df[["match_id", "result_label", "goal_difference_label", "total_goals_label", "over_2_5_label"]].copy()
        df = pd.merge(df, labels_sub, on="match_id", how="left")

    print(f"Generated match_features.csv with shape {df.shape}")
    return df
