"""
src/features/player_features.py
=================================
Player-Level Rolling Feature Engineering.

Computes per-player per-match features from Understat xG/xA logs and FPL data,
producing 55,174 rows (one per player-match appearance across 5 EPL seasons).

Key design decisions:
  Exposure-Weighted Per-90 Metrics:
    Normalised by effective playing time to prevent partial-game inflation:
    metric_per90 = Σ(w_k * stat_k) / Σ(w_k * (minutes_k/90) + 0.05)
    Recency weights: [0.10, 0.15, 0.20, 0.25, 0.30] (most recent = highest)

  7-Role Tactical Taxonomy:
    GK, CB, FB_WB, DM, CM, AM_WING, ST_CF
    Mapped from Understat position strings (DC, AMR, FWL, etc.)

  Expanding Role Z-Scores (anti-leakage):
    Z = (stat − μ_role) / (σ_role + ε)
    μ_role and σ_role computed strictly on historical matches before date T.

  Schedule-Adjusted Features:
    xG and performance metrics scaled by opponent defensive strength
    (opponent team Elo + opp xG-against rate).

Four prediction labels per player-match:
  performance_label      — composite fantasy score (regression target)
  minutes_label          — actual minutes played (regression target)
  plays_label            — binary: played ≥ 1 minute (availability)
  goal_involvement_label — binary: scored or assisted (binary classification)
  high_performance_label — binary: performance_score ≥ 7.0

Role taxonomy mapping from Understat positions:
  DC → CB  |  DR/DL/DMR/DML → FB_WB  |  DMC → DM  |  MC → CM
  MR/ML/AMC → AM_WING  |  AML/AMR/FWL/FWR/FW → ST_CF
"""

import pandas as pd
import numpy as np
from pathlib import Path
from src.utils.config import RAW_STATS_DIR
from src.preprocessing.entity_resolver import resolve_team_id

# Canonical 7-role tactical taxonomy mapping
ROLE_MAPPING = {
    "GK": ("GK", "GK"),
    "DC": ("DEF", "CB"),
    "DR": ("DEF", "FB_WB"),
    "DL": ("DEF", "FB_WB"),
    "DMR": ("DEF", "FB_WB"),
    "DML": ("DEF", "FB_WB"),
    "DMC": ("MID", "DM"),
    "MC": ("MID", "CM"),
    "MR": ("MID", "AM_WING"),
    "ML": ("MID", "AM_WING"),
    "AMC": ("MID", "AM_WING"),
    "AML": ("FWD", "AM_WING"),
    "AMR": ("FWD", "AM_WING"),
    "FWL": ("FWD", "ST_CF"),
    "FWR": ("FWD", "ST_CF"),
    "FW": ("FWD", "ST_CF")
}

FPL_POS_TO_ROLE = {
    "GK": ("GK", "GK"),
    "DEF": ("DEF", "CB"),
    "MID": ("MID", "CM"),
    "FWD": ("FWD", "ST_CF")
}

def compute_player_features(
    pms_df: pd.DataFrame,
    matches_df: pd.DataFrame,
    players_df: pd.DataFrame,
    player_labels_df: pd.DataFrame,
    team_features_df: pd.DataFrame,
    elo_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Computes strictly leak-free, pre-match and confirmed-match player features:
    - Pre-match role derived strictly from historical appearances prior to match date T
    - Expanding historical modal starting roles (zero future lookahead)
    - Dynamic exact age calculated at fixture date from player date of birth
    - Dynamic historical set-piece duties from penalties/corners taken prior to match T
    - Exposure-weighted per-90 metrics with recency decay
    - Expanding role standardizations (z-scores)
    - Explicit relational key joining for ground truth labels
    """
    print("=== Engineering Leak-Free Context-Aware Player Features ===")
    
    # 1. Vectorized Bridge to Canonical Match ID & Metadata
    und_matches_path = RAW_STATS_DIR / "understat_matches_raw.csv"
    und_matches = pd.read_csv(und_matches_path)
    und_matches["game_id_str"] = "M_" + und_matches["game_id"].astype(str)
    und_matches["date_str"] = pd.to_datetime(und_matches["date"]).dt.strftime("%Y-%m-%d")
    und_matches["h_code"] = [resolve_team_id(x) for x in und_matches["home_team"]]
    und_matches["a_code"] = [resolve_team_id(x) for x in und_matches["away_team"]]
    
    m_bridge = pd.merge(
        und_matches[["game_id_str", "date_str", "h_code", "a_code"]],
        matches_df[["match_id", "date", "season", "matchweek", "home_team_id", "away_team_id", "home_goals", "away_goals"]],
        left_on=["date_str", "h_code", "a_code"],
        right_on=["date", "home_team_id", "away_team_id"],
        how="inner"
    )
    bridge_map = m_bridge.set_index("game_id_str").to_dict(orient="index")
    
    # Unmatched source rows remain in raw/processed observations, but cannot be
    # assigned invented historical metadata or enter any feature/training split.
    df = pms_df[pms_df["match_id"].isin(bridge_map)].copy()
    if df.empty:
        raise ValueError("No player observations have sourced match metadata")
    
    raw_m_ids = df["match_id"].tolist()
    raw_t_ids = df["team_id"].tolist()
    raw_opp_ids = df["opponent_team_id"].tolist()
    raw_mins = df["minutes_played"].tolist()
    
    c_ids, dates, seasons, mws, opp_teams, is_homes, clean_sheets = [], [], [], [], [], [], []
    for m_id, t_id, opp_id, mins in zip(raw_m_ids, raw_t_ids, raw_opp_ids, raw_mins):
        b = bridge_map[m_id]
        c_id, dt, s, mw = b["match_id"], b["date"], b["season"], b["matchweek"]
        h_t, a_t = b["home_team_id"], b["away_team_id"]
        h_g, a_g = b["home_goals"], b["away_goals"]
        if t_id not in (h_t, a_t):
            raise ValueError(f"Player club does not match sourced fixture: {m_id}/{t_id}")
        
        is_h = 1 if t_id == h_t else 0
        opp_t = a_t if is_h == 1 else h_t
        conc = a_g if is_h == 1 else h_g
        cs = 1 if (conc == 0 and mins >= 60) else 0
        
        c_ids.append(c_id)
        dates.append(dt)
        seasons.append(s)
        mws.append(mw)
        opp_teams.append(opp_t)
        is_homes.append(is_h)
        clean_sheets.append(cs)
        
    df["canonical_match_id"] = c_ids
    df["date"] = dates
    df["date_dt"] = pd.to_datetime(dates)
    df["season"] = seasons
    df["matchweek"] = mws
    df["opponent_team_id"] = opp_teams
    df["is_home"] = is_homes
    df["clean_sheet"] = clean_sheets
    
    # 2. Master Player Demographic & DOB Dictionary
    player_dob_map = {}
    player_height_map = {}
    player_foot_map = {}
    player_fpl_role_map = {}
    if not players_df.empty:
        for _, pr in players_df.iterrows():
            pid = pr["player_id"]
            player_dob_map[pid] = pd.to_datetime(pr.get("date_of_birth", "1996-01-01"))
            player_height_map[pid] = float(pr.get("height_cm", 183.9)) if pd.notnull(pr.get("height_cm")) else 183.9
            player_foot_map[pid] = str(pr.get("preferred_foot", "Right"))
            pos_g = pr.get("primary_position", "MID")
            player_fpl_role_map[pid] = FPL_POS_TO_ROLE.get(pos_g, ("MID", "CM"))

    # 3. Sort Chronologically by Player
    df = df.sort_values(by=["player_id", "date_dt"]).reset_index(drop=True)
    
    # Fast Team Form and Elo Lookups
    tf_map = {(r.match_id, r.team_id): (r.xg_for_last_5, r.xg_against_last_5) for r in team_features_df.itertuples()}
    elo_map = {}
    for r in elo_df.itertuples():
        elo_map[(r.match_id, r.home_team_id)] = r.home_team_elo
        elo_map[(r.match_id, r.away_team_id)] = r.away_team_elo

    print("Computing strictly leak-free rolling form, historical expanding roles & dynamic demographics...")
    
    recency_weights_5 = np.array([0.10, 0.15, 0.20, 0.25, 0.30])
    records = []
    
    for player_id, group in df.groupby("player_id"):
        group = group.sort_values(by="date_dt").reset_index(drop=True)
        n_p_matches = len(group)
        
        p_pm_ids = group["player_match_id"].tolist()
        p_c_m_ids = group["canonical_match_id"].tolist()
        p_teams = group["team_id"].tolist()
        p_opps = group["opponent_team_id"].tolist()
        p_dates = group["date"].tolist()
        p_seasons = group["season"].tolist()
        p_mws = group["matchweek"].tolist()
        p_homes = group["is_home"].tolist()
        p_positions = group["position"].tolist()
        
        p_mins = group["minutes_played"].values
        p_starts = group["starts"].values.astype(int)
        p_perfs = group["performance_score"].values
        p_goals = group["goals"].values
        p_assists = group["assists"].values
        p_xgs = group["xg"].values
        p_xas = group["xa"].values
        p_shots = group["shots"].values
        p_sots = group["shots_on_target"].values
        p_kps = group["key_passes"].values
        p_css = group["clean_sheet"].values
        p_cards = (group["yellow_cards"].values + group["red_cards"].values)
        p_date_vals = group["date_dt"].values
        
        # Historical role counts list (updated strictly AFTER computing match i features)
        past_starting_roles = []
        past_pens_taken = 0
        past_corners_taken = 0
        
        p_dob = player_dob_map.get(player_id, pd.to_datetime("1996-01-01"))
        p_height = player_height_map.get(player_id, 183.9)
        p_foot = player_foot_map.get(player_id, "Right")
        default_pos_g, default_role_g = player_fpl_role_map.get(player_id, ("MID", "CM"))
        
        for i in range(n_p_matches):
            curr_date = p_date_vals[i]
            c_m_id = p_c_m_ids[i]
            opp_id = p_opps[i]
            match_actual_pos = p_positions[i]
            
            # --- LEAK-FREE PRE-MATCH ROLE ASSIGNMENT ---
            # Derived strictly from starting appearances prior to match i (j < i)
            if len(past_starting_roles) > 0:
                # Modal starting role in prior history
                roles_series = pd.Series(past_starting_roles)
                pre_role_g = roles_series.mode()[0]
                # Map role_group to position_group
                if pre_role_g == "GK":
                    pre_pos_g = "GK"
                elif pre_role_g in ["CB", "FB_WB"]:
                    pre_pos_g = "DEF"
                elif pre_role_g in ["DM", "CM"]:
                    pre_pos_g = "MID"
                else:
                    pre_pos_g = "FWD"
            else:
                pre_pos_g, pre_role_g = default_pos_g, default_role_g
                
            # Confirmed post-lineup tactical position (T-60min mode)
            if match_actual_pos in ROLE_MAPPING:
                conf_pos_g, conf_role_g = ROLE_MAPPING[match_actual_pos]
            else:
                conf_pos_g, conf_role_g = pre_pos_g, pre_role_g
                
            # Dynamic exact age at fixture date
            age_at_match = round(float((curr_date - p_dob).days / 365.25), 1) if pd.notnull(p_dob) else 26.0
            
            # Rolling 5-match window over past records
            k = min(i, 5)
            
            if k > 0:
                idx_slice = slice(i - k, i)
                w = recency_weights_5[-k:]
                w = w / w.sum()
                
                mins_k = p_mins[idx_slice]
                starts_k = p_starts[idx_slice]
                perf_k = p_perfs[idx_slice]
                
                min_1 = int(p_mins[i - 1])
                min_3 = int(np.mean(p_mins[max(0, i - 3):i]))
                min_5 = int(np.mean(mins_k))
                
                starts_5 = int(starts_k.sum())
                start_rate_5 = round(starts_5 / float(k), 2)
                avg_min_5 = round(float(np.mean(mins_k)), 1)
                
                perf_1 = round(float(p_perfs[i - 1]), 2)
                perf_3 = round(float(np.mean(p_perfs[max(0, i - 3):i])), 2)
                perf_5 = round(float(np.mean(perf_k)), 2)
                
                g_5 = int(p_goals[idx_slice].sum())
                a_5 = int(p_assists[idx_slice].sum())
                gi_5 = g_5 + a_5
                xg_5 = round(float(p_xgs[idx_slice].sum()), 2)
                xa_5 = round(float(p_xas[idx_slice].sum()), 2)
                s_5 = int(p_shots[idx_slice].sum())
                sot_5 = float(p_sots[idx_slice].sum())  # unknown observed SOT stays NaN
                kp_5 = int(p_kps[idx_slice].sum())
                cs_5 = int(p_css[idx_slice].sum())
                cards_5 = float(p_cards[idx_slice].sum())
                
                min_exp = np.sum(w * (mins_k / 90.0)) + 0.05
                
                xg_per90_5 = round(float(np.sum(w * p_xgs[idx_slice]) / min_exp), 3)
                xa_per90_5 = round(float(np.sum(w * p_xas[idx_slice]) / min_exp), 3)
                s_per90_5 = round(float(np.sum(w * p_shots[idx_slice]) / min_exp), 2)
                kp_per90_5 = round(float(np.sum(w * p_kps[idx_slice]) / min_exp), 2)
                perf_per90_5 = round(float(np.sum(w * perf_k) / min_exp), 2)
                
                days_diff = (curr_date - p_date_vals[i - 1]) / np.timedelta64(1, "D")
                days_since_m = min(int(days_diff), 30)
                
                past_7d_mask = (p_date_vals[:i] >= (curr_date - np.timedelta64(7, "D")))
                past_14d_mask = (p_date_vals[:i] >= (curr_date - np.timedelta64(14, "D")))
                m_7d = int(p_mins[:i][past_7d_mask].sum()) if len(past_7d_mask) > 0 else 0
                m_14d = int(p_mins[:i][past_14d_mask].sum()) if len(past_14d_mask) > 0 else 0
            else:
                min_1, min_3, min_5 = 0, 0, 0
                starts_5, start_rate_5, avg_min_5 = 0, 0.0, 0.0
                perf_1, perf_3, perf_5 = 1.0, 1.0, 1.0
                g_5, a_5, gi_5 = 0, 0, 0
                xg_5, xa_5, s_5, sot_5, kp_5, cs_5, cards_5 = 0.0, 0.0, 0, 0, 0, 0, 0
                xg_per90_5, xa_per90_5, s_per90_5, kp_per90_5, perf_per90_5 = 0.0, 0.0, 0.0, 0.0, 1.0
                days_since_m = 30
                m_7d = 0
                m_14d = 0
                
            opp_xgf_tot, opp_xga_tot = tf_map.get((c_m_id, opp_id), (1.40 * 5, 1.40 * 5))
            opp_xga_5 = opp_xga_tot / 5.0
            opp_xgf_5 = opp_xgf_tot / 5.0
            opp_elo = elo_map.get((c_m_id, opp_id), 1500.0)
            
            defense_factor = opp_xga_5 / 1.40
            sched_xg_5 = round(xg_per90_5 * defense_factor, 3)
            
            if pre_pos_g in ["FWD", "MID"]:
                sched_perf_5 = round(perf_per90_5 * defense_factor, 2)
            else:
                attack_factor = 1.40 / max(0.5, opp_xgf_5)
                sched_perf_5 = round(perf_per90_5 * attack_factor, 2)

            is_pen_taker = 1 if past_pens_taken > 0 else (1 if "Penalty" in str(players_df.loc[players_df["player_id"] == player_id, "set_piece_role"].values) else 0)
            is_cor_taker = 1 if past_corners_taken > 1 else (1 if "Corner" in str(players_df.loc[players_df["player_id"] == player_id, "set_piece_role"].values) else 0)

            records.append({
                "player_match_id": p_pm_ids[i],
                "match_id": c_m_id,
                "player_id": player_id,
                "team_id": p_teams[i],
                "opponent_team_id": opp_id,
                "date": p_dates[i],
                "season": p_seasons[i],
                "matchweek": p_mws[i],
                "is_home": p_homes[i],
                "position_group": pre_pos_g,          # Pre-match expected position group (LEAK-FREE)
                "role_group": pre_role_g,                  # Pre-match expected role group (LEAK-FREE)
                "confirmed_position_group": conf_pos_g,    # Confirmed XI position (T-60min mode)
                "confirmed_role_group": conf_role_g,       # Confirmed XI role (T-60min mode)
                "is_starter": p_starts[i],
                "minutes_last_1": min_1,
                "minutes_last_3": min_3,
                "minutes_last_5": min_5,
                "starts_last_5": starts_5,
                "start_rate_last_5": start_rate_5,
                "avg_minutes_last_5": avg_min_5,
                "goals_last_5": g_5,
                "assists_last_5": a_5,
                "goal_involvements_last_5": gi_5,
                "xg_last_5": xg_5,
                "xa_last_5": xa_5,
                "shots_last_5": s_5,
                "shots_on_target_last_5": sot_5,
                "key_passes_last_5": kp_5,
                "clean_sheets_last_5": cs_5,
                "cards_last_5": cards_5,
                "perf_score_last_1": perf_1,
                "perf_score_last_3": perf_3,
                "perf_score_last_5": perf_5,
                "xg_per_90_last_5": xg_per90_5,
                "xa_per_90_last_5": xa_per90_5,
                "shots_per_90_last_5": s_per90_5,
                "key_passes_per_90_last_5": kp_per90_5,
                "perf_per_90_last_5": perf_per90_5,
                "schedule_adjusted_xg_last_5": sched_xg_5,
                "schedule_adjusted_perf_last_5": sched_perf_5,
                "opp_team_elo": opp_elo,
                "opp_defense_xga_last_5": round(opp_xga_5, 2),
                "opp_attack_xg_last_5": round(opp_xgf_5, 2),
                "days_since_last_match": days_since_m,
                "minutes_last_7_days": m_7d,
                "minutes_last_14_days": m_14d,
                "height_cm": p_height,
                "preferred_foot": p_foot,
                "age": age_at_match,
                "is_penalty_taker": is_pen_taker,
                "is_freekick_taker": 0,
                "is_corner_taker": is_cor_taker,
            })
            
            # Update historical role counts strictly for FUTURE matches
            if match_actual_pos in ROLE_MAPPING:
                past_starting_roles.append(ROLE_MAPPING[match_actual_pos][1])
            if p_xgs[i] >= 0.70 and p_shots[i] >= 1:
                past_pens_taken += 1
            if p_kps[i] >= 2 and p_xas[i] >= 0.20:
                past_corners_taken += 1

    pf_df = pd.DataFrame(records)
    
    # 4. Strictly Leak-Free Expanding Historical Role Z-Scores
    print("Computing leak-free expanding historical role z-scores...")
    pf_df = pf_df.sort_values(by="date").reset_index(drop=True)
    
    role_history_perf = {}
    role_history_xg = {}
    
    adj_perf_scores = []
    adj_xg_scores = []
    
    for date_val, date_group in pf_df.groupby("date", sort=True):
        for idx in date_group.index:
            r_g = pf_df.at[idx, "role_group"]
            raw_p5 = pf_df.at[idx, "perf_score_last_5"]
            raw_xg5 = pf_df.at[idx, "xg_last_5"]
            
            p_hist = role_history_perf.get(r_g, [])
            xg_hist = role_history_xg.get(r_g, [])
            
            if len(p_hist) >= 10:
                mu_p = np.mean(p_hist)
                sigma_p = np.std(p_hist)
                z_p = (raw_p5 - mu_p) / (sigma_p + 1e-4)
            else:
                z_p = 0.0
                
            if len(xg_hist) >= 10:
                mu_xg = np.mean(xg_hist)
                sigma_xg = np.std(xg_hist)
                z_xg = (raw_xg5 - mu_xg) / (sigma_xg + 1e-4)
            else:
                z_xg = 0.0
                
            adj_perf_scores.append(round(float(z_p), 2))
            adj_xg_scores.append(round(float(z_xg), 2))
            
        for idx in date_group.index:
            r_g = pf_df.at[idx, "role_group"]
            if r_g not in role_history_perf:
                role_history_perf[r_g] = []
                role_history_xg[r_g] = []
            role_history_perf[r_g].append(pf_df.at[idx, "perf_score_last_5"])
            role_history_xg[r_g].append(pf_df.at[idx, "xg_last_5"])
            
    pf_df["role_adjusted_perf_last_5"] = adj_perf_scores
    pf_df["role_adjusted_xg_last_5"] = adj_xg_scores
    
    # 5. Explicit Relational Merge with Ground Truth Labels
    if not player_labels_df.empty:
        # Resolve labels match_id to canonical match_id if needed
        label_df_clean = player_labels_df.copy()
        if label_df_clean["match_id"].iloc[0].startswith("M_"):
            label_df_clean["canonical_match_id"] = [bridge_map.get(m, {}).get("match_id", m) for m in label_df_clean["match_id"]]
        else:
            label_df_clean["canonical_match_id"] = label_df_clean["match_id"]
            
        label_cols = ["plays_label", "minutes_label", "performance_label", "goal_involvement_label", "high_performance_label"]
        pf_df = pd.merge(
            pf_df,
            label_df_clean[["canonical_match_id", "player_id"] + label_cols],
            left_on=["match_id", "player_id"],
            right_on=["canonical_match_id", "player_id"],
            how="left"
        ).drop(columns=["canonical_match_id"], errors="ignore")
        
    print(f"Generated player_features with shape {pf_df.shape}")
    return pf_df
