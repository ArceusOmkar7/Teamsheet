import pandas as pd
import numpy as np
from pathlib import Path
from src.utils.config import RAW_STATS_DIR
from src.preprocessing.entity_resolver import resolve_team_id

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

def compute_player_features(
    pms_df: pd.DataFrame,
    matches_df: pd.DataFrame,
    players_df: pd.DataFrame,
    player_labels_df: pd.DataFrame,
    team_features_df: pd.DataFrame,
    elo_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Computes context-aware, exposure-weighted, schedule-adjusted, leak-free pre-match player features
    across all 55,174 player-match appearance records in high-performance vectorized operations.
    """
    print("=== Engineering Context-Aware Player Features ===")
    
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
    
    df = pms_df.copy()
    
    # Fast vectorized lookup via zip
    raw_m_ids = df["match_id"].tolist()
    raw_t_ids = df["team_id"].tolist()
    raw_opp_ids = df["opponent_team_id"].tolist()
    raw_mins = df["minutes_played"].tolist()
    
    c_ids, dates, seasons, mws, opp_teams, is_homes, clean_sheets = [], [], [], [], [], [], []
    for m_id, t_id, opp_id, mins in zip(raw_m_ids, raw_t_ids, raw_opp_ids, raw_mins):
        b = bridge_map.get(m_id, {})
        c_id = b.get("match_id", m_id)
        dt = b.get("date", "2020-09-12")
        s = b.get("season", "2020-2021")
        mw = b.get("matchweek", 1)
        h_t = b.get("home_team_id", t_id)
        a_t = b.get("away_team_id", opp_id)
        h_g = b.get("home_goals", 1)
        a_g = b.get("away_goals", 1)
        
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
    
    # 2. Assign 7-role positional taxonomy
    starters = df[df["position"].isin(ROLE_MAPPING.keys())].copy()
    starters["role_group"] = [ROLE_MAPPING[x][1] for x in starters["position"]]
    starters["pos_group"] = [ROLE_MAPPING[x][0] for x in starters["position"]]
    
    player_modal_role = starters.groupby("player_id")["role_group"].agg(lambda x: x.mode()[0]).to_dict()
    player_modal_pos = starters.groupby("player_id")["pos_group"].agg(lambda x: x.mode()[0]).to_dict()
    
    fpl_pos_to_role = {"GK": ("GK", "GK"), "DEF": ("DEF", "CB"), "MID": ("MID", "CM"), "FWD": ("FWD", "ST_CF")}
    fpl_player_role = {}
    if not players_df.empty:
        for _, pr in players_df.iterrows():
            pos_g = pr.get("primary_position", "MID")
            fpl_player_role[pr["player_id"]] = fpl_pos_to_role.get(pos_g, ("MID", "CM"))

    raw_pos = df["position"].tolist()
    raw_pids = df["player_id"].tolist()
    pos_groups, role_groups = [], []
    for pos, p_id in zip(raw_pos, raw_pids):
        if pos in ROLE_MAPPING:
            pos_g, role_g = ROLE_MAPPING[pos]
        elif p_id in player_modal_role:
            role_g = player_modal_role[p_id]
            pos_g = player_modal_pos[p_id]
        elif p_id in fpl_player_role:
            pos_g, role_g = fpl_player_role[p_id]
        else:
            pos_g, role_g = "MID", "CM"
        pos_groups.append(pos_g)
        role_groups.append(role_g)
        
    df["position_group"] = pos_groups
    df["role_group"] = role_groups

    # 3. Sort chronologically by player
    df = df.sort_values(by=["player_id", "date_dt"]).reset_index(drop=True)
    
    # Pre-build fast lookup dictionaries
    tf_map = {(r.match_id, r.team_id): (r.xg_for_last_5, r.xg_against_last_5) for r in team_features_df.itertuples()}
    elo_map = {}
    for r in elo_df.itertuples():
        elo_map[(r.match_id, r.home_team_id)] = r.home_team_elo
        elo_map[(r.match_id, r.away_team_id)] = r.away_team_elo

    print("Computing exposure-weighted rolling form & schedule adjustments...")
    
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
        p_pos_groups = group["position_group"].tolist()
        p_roles = group["role_group"].tolist()
        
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
        
        for i in range(n_p_matches):
            curr_date = p_date_vals[i]
            c_m_id = p_c_m_ids[i]
            opp_id = p_opps[i]
            pos_grp = p_pos_groups[i]
            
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
                sot_5 = int(p_sots[idx_slice].sum())
                kp_5 = int(p_kps[idx_slice].sum())
                cs_5 = int(p_css[idx_slice].sum())
                cards_5 = int(p_cards[idx_slice].sum())
                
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
            
            if pos_grp in ["FWD", "MID"]:
                sched_perf_5 = round(perf_per90_5 * defense_factor, 2)
            else:
                attack_factor = 1.40 / max(0.5, opp_xgf_5)
                sched_perf_5 = round(perf_per90_5 * attack_factor, 2)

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
                "position_group": pos_grp,
                "role_group": p_roles[i],
                "is_starter": int(p_starts[i]),
                # Involvement form
                "minutes_last_1": min_1,
                "minutes_last_3": min_3,
                "minutes_last_5": min_5,
                "starts_last_5": starts_5,
                "start_rate_last_5": start_rate_5,
                "avg_minutes_last_5": avg_min_5,
                # Form metrics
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
                # Exposure-weighted per-90 metrics
                "xg_per_90_last_5": xg_per90_5,
                "xa_per_90_last_5": xa_per90_5,
                "shots_per_90_last_5": s_per90_5,
                "key_passes_per_90_last_5": kp_per90_5,
                "perf_per_90_last_5": perf_per90_5,
                # Schedule-adjusted metrics
                "schedule_adjusted_xg_last_5": sched_xg_5,
                "schedule_adjusted_perf_last_5": sched_perf_5,
                # Matchup context
                "opp_team_elo": round(opp_elo, 2),
                "opp_defense_xga_last_5": round(opp_xga_5, 3),
                "opp_attack_xg_last_5": round(opp_xgf_5, 3),
                # Workload & fatigue
                "days_since_last_match": days_since_m,
                "minutes_last_7_days": int(m_7d),
                "minutes_last_14_days": int(m_14d)
            })

    player_feat_df = pd.DataFrame(records)
    
    # 4. Expanding cumulative historical role z-scores (Zero leakage)
    print("Computing leak-free expanding historical role z-scores...")
    player_feat_df["date_dt"] = pd.to_datetime(player_feat_df["date"])
    player_feat_df = player_feat_df.sort_values(by="date_dt").reset_index(drop=True)
    
    role_z_perf, role_z_xg = [], []
    role_stats = {r: {"count": 0, "sum_p": 0.0, "sum_sq_p": 0.0, "sum_xg": 0.0, "sum_sq_xg": 0.0} 
                  for r in ["GK", "CB", "FB_WB", "DM", "CM", "AM_WING", "ST_CF"]}
    
    for match_date, date_group in player_feat_df.groupby("date_dt", sort=True):
        tuples = list(date_group[["role_group", "perf_score_last_5", "xg_last_5"]].itertuples(index=True))
        
        # Calculate z-scores using past history
        for row in tuples:
            idx = row[0]
            rg = row[1]
            p_val = float(row[2])
            xg_val = float(row[3])
            
            st = role_stats[rg]
            if st["count"] >= 30:
                mean_p = st["sum_p"] / st["count"]
                var_p = max(0.01, (st["sum_sq_p"] / st["count"]) - (mean_p ** 2))
                std_p = np.sqrt(var_p)
                z_p = round((p_val - mean_p) / std_p, 3)
                
                mean_xg = st["sum_xg"] / st["count"]
                var_xg = max(0.001, (st["sum_sq_xg"] / st["count"]) - (mean_xg ** 2))
                std_xg = np.sqrt(var_xg)
                z_xg = round((xg_val - mean_xg) / std_xg, 3)
            else:
                z_p = 0.0
                z_xg = 0.0
                
            role_z_perf.append((idx, z_p))
            role_z_xg.append((idx, z_xg))
            
        # Update running cumulative stats after evaluating this date
        for row in tuples:
            rg = row[1]
            p_val = float(row[2])
            xg_val = float(row[3])
            
            role_stats[rg]["count"] += 1
            role_stats[rg]["sum_p"] += p_val
            role_stats[rg]["sum_sq_p"] += p_val ** 2
            role_stats[rg]["sum_xg"] += xg_val
            role_stats[rg]["sum_sq_xg"] += xg_val ** 2
            
    z_p_dict = dict(role_z_perf)
    z_xg_dict = dict(role_z_xg)
    player_feat_df["role_adjusted_perf_last_5"] = player_feat_df.index.map(z_p_dict)
    player_feat_df["role_adjusted_xg_last_5"] = player_feat_df.index.map(z_xg_dict)

    # 5. Merge Player Demographics & Set Piece Roles (from players_df)
    if not players_df.empty:
        p_demo = players_df.set_index("player_id")[["height_cm", "preferred_foot", "age", "set_piece_role"]].to_dict(orient="index")
        
        heights, feet, ages, pen_takers, fk_takers, corner_takers = [], [], [], [], [], []
        for p_id in player_feat_df["player_id"].tolist():
            demo = p_demo.get(p_id, {})
            h = demo.get("height_cm", 183.9)
            f = demo.get("preferred_foot", "Right")
            a = demo.get("age", 26.0)
            sp = str(demo.get("set_piece_role", ""))
            
            heights.append(h if pd.notnull(h) else 183.9)
            feet.append(f if pd.notnull(f) else "Right")
            ages.append(a if pd.notnull(a) else 26.0)
            pen_takers.append(1 if "Penalty" in sp else 0)
            fk_takers.append(1 if "Free-Kick" in sp else 0)
            corner_takers.append(1 if "Corner" in sp else 0)
            
        player_feat_df["height_cm"] = heights
        player_feat_df["preferred_foot"] = feet
        player_feat_df["age"] = ages
        player_feat_df["is_penalty_taker"] = pen_takers
        player_feat_df["is_freekick_taker"] = fk_takers
        player_feat_df["is_corner_taker"] = corner_takers
    else:
        player_feat_df["height_cm"] = 183.9
        player_feat_df["preferred_foot"] = "Right"
        player_feat_df["age"] = 26.0
        player_feat_df["is_penalty_taker"] = 0
        player_feat_df["is_freekick_taker"] = 0
        player_feat_df["is_corner_taker"] = 0

    # 6. Merge Player Target Labels (from player_labels_df)
    if not player_labels_df.empty:
        # Create map from player_match_id to label values
        label_cols = ["plays_label", "minutes_label", "performance_label", "goal_involvement_label", "high_performance_label"]
        p_label_dict = player_labels_df[label_cols].set_index(pms_df["player_match_id"]).to_dict(orient="index")
        
        pm_ids = player_feat_df["player_match_id"].tolist()
        for col in label_cols:
            player_feat_df[col] = [p_label_dict.get(pm_id, {}).get(col, 0) for pm_id in pm_ids]

    player_feat_df = player_feat_df.drop(columns=["date_dt"])
    print(f"Generated player_features with shape {player_feat_df.shape}")
    return player_feat_df
