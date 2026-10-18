"""
src/preprocessing/build_schema.py
===================================
Phase 1 & 2 Data Ingestion and Schema Normalization.

Reads raw data from multiple third-party sources, applies entity resolution,
computes match labels, and writes a normalized relational schema to both CSV
files (data/processed/) and an indexed SQLite database (football_pred.db).

Data Sources:
  Football-Data.co.uk   — Historical EPL match results, Bet365 odds (Seasons 2020-2025)
  Understat             — xG, xA, shots, key passes per player per match
  FPL API               — Squad lists, player positions, injury availability
  Open-Meteo API        — Historical weather (temp, rain, wind) for each match

Output Tables (data/processed/):
  matches.csv            — 1,900 fixture rows (match_id, date, teams, result, goals)
  players.csv            — ~600 unique EPL players (player_id, name, position, team)
  player_match_stats.csv — 55,174 player-match logs (xG, xA, minutes, shots, ...)
  player_labels.csv      — 55,174 rows: performance_score, minutes, plays, goal_involvement
  match_labels.csv       — 1,900 rows: result_label, goal_difference, total_goals, over_2.5
  odds.csv               — 1,900 rows: Bet365 home/draw/away pre-closing odds (B365H/D/A, Fri/Tue) + implied probs

Legacy Derived Performance Index (not an observed fantasy score):
  score = 2*(min/90) + 4*goals + 3*assists + 0.5*sot + 0.3*kp + ... − 1*yellow − 3*red
          + 2*(clean_sheet_bonus for GK/DEF ≥ 60 min)
  Missing SOT stays NaN in observed statistics. A separately named shot_activity_proxy
  preserves the historical index definition for model compatibility; proxy use is flagged.

Run directly:
  uv run python -m src.preprocessing.build_schema
"""

import pandas as pd
import numpy as np
import uuid
import sqlite3
from pathlib import Path
from src.utils.config import RAW_FOOTBALL_DATA_DIR, RAW_AVAILABILITY_DIR, RAW_WEATHER_DIR, RAW_STATS_DIR, PROCESSED_DIR, EPL_STADIUMS
from src.preprocessing.entity_resolver import resolve_team_id, FULL_TEAM_NAMES

def observed_understat_counts(row):
    """Unknown measurements stay missing; a shot count cannot supply shots on target."""
    return {key: float(row[key]) if key in row and pd.notna(row[key]) else np.nan
            for key in ["shots_on_target", "yellow_cards", "red_cards"]}


def calculate_performance_score(row):
    """
    Computes custom player performance score based on PLAN.md Section 5 formula:
    performance_score = 
        2 * (minutes / 90) + 4 * goals + 3 * assists + 0.5 * shots_on_target
        + 0.3 * key_passes + 0.2 * successful_dribbles + 0.1 * progressive_passes
        + 0.1 * progressive_carries + 0.2 * tackles + 0.2 * interceptions
        + 0.1 * clearances + 0.1 * aerials_won - 1 * yellow_cards - 3 * red_cards
        + 2 * clean_sheet_bonus_def_gk
    """
    minutes = row.get("minutes_played", 0) or 0
    goals = row.get("goals", 0) or 0
    assists = row.get("assists", 0) or 0
    # This is a derived legacy index, not an observed fantasy score. Its shot
    # activity proxy preserves model compatibility but never becomes sourced SOT.
    sot = row.get("shots_on_target", 0)
    sot = float(sot) if pd.notna(sot) else 0.0
    shot_activity_proxy = row.get("shot_activity_proxy", 0) or 0
    key_passes = row.get("key_passes", 0) or 0
    dribbles = row.get("successful_dribbles", 0) or 0
    prog_passes = row.get("progressive_passes", 0) or 0
    prog_carries = row.get("progressive_carries", 0) or 0
    tackles = row.get("tackles", 0) or 0
    interceptions = row.get("interceptions", 0) or 0
    clearances = row.get("clearances", 0) or 0
    aerials = row.get("aerials_won", 0) or 0
    yellows = row.get("yellow_cards", 0)
    reds = row.get("red_cards", 0)
    yellows = float(yellows) if pd.notna(yellows) else 0.0
    reds = float(reds) if pd.notna(reds) else 0.0
    
    pos = str(row.get("position", "")).upper()
    is_def_gk = any(p in pos for p in ["GK", "DEF", "CB", "LB", "RB", "WB"])
    clean_sheet = row.get("clean_sheet", False)
    cs_bonus = 2.0 if (is_def_gk and clean_sheet and minutes >= 60) else 0.0

    score = (
        2.0 * (minutes / 90.0)
        + 4.0 * goals
        + 3.0 * assists
        + 0.5 * sot
        + 0.5 * shot_activity_proxy
        + 0.3 * key_passes
        + 0.2 * dribbles
        + 0.1 * prog_passes
        + 0.1 * prog_carries
        + 0.2 * tackles
        + 0.2 * interceptions
        + 0.1 * clearances
        + 0.1 * aerials
        - 1.0 * yellows
        - 3.0 * reds
        + cs_bonus
    )
    return round(score, 3)

def build_schema_tables():
    print("=== Assembling Processed Relational Schema Tables ===")
    
    # 1. TEAMS TABLE
    teams_list = []
    for code, full_name in FULL_TEAM_NAMES.items():
        stadium_info = EPL_STADIUMS.get(full_name, EPL_STADIUMS.get(resolve_team_id(full_name), {}))
        stadium = stadium_info.get("venue", "Unknown Stadium") if isinstance(stadium_info, dict) else "Unknown Stadium"
        teams_list.append({
            "team_id": code,
            "team_name": full_name,
            "league": "Premier League",
            "country": "England",
            "stadium": stadium,
            "squad_market_value": np.nan,
            "squad_depth_score": np.nan
        })
    teams_df = pd.DataFrame(teams_list)
    teams_df.to_csv(PROCESSED_DIR / "teams.csv", index=False)
    print(f"1. Saved teams.csv ({len(teams_df)} rows)")

    # Load Football-Data raw matches
    fb_path = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
    if fb_path.exists():
        raw_matches = pd.read_csv(fb_path)
    else:
        raw_matches = pd.DataFrame()
        
    # Load Weather raw matches
    w_path = RAW_WEATHER_DIR / "matches_weather_raw.csv"
    raw_weather = pd.read_csv(w_path) if w_path.exists() else pd.DataFrame()

    # 2. MATCHES TABLE & ODDS TABLE
    matches_list = []
    odds_list = []
    
    if not raw_matches.empty:
        for idx, row in raw_matches.iterrows():
            date_dt = pd.to_datetime(row["Date"], dayfirst=True, errors="coerce")
            date_str = date_dt.strftime("%Y-%m-%d") if pd.notnull(date_dt) else str(row["Date"])
            
            home_code = resolve_team_id(row["HomeTeam"])
            away_code = resolve_team_id(row["AwayTeam"])
            
            season = str(row.get("Season", "2020-2021"))
            match_id = f"{season[:4]}_{home_code}_VS_{away_code}"
            
            # Weather lookup
            weather_row = {}
            if not raw_weather.empty:
                w_match = raw_weather[(raw_weather["HomeTeam"] == row["HomeTeam"]) & (raw_weather["Date"] == date_str)]
                if not w_match.empty:
                    weather_row = w_match.iloc[0].to_dict()

            h_goals = row.get("FTHG", np.nan)
            a_goals = row.get("FTAG", np.nan)
            
            # Matches row
            matches_list.append({
                "match_id": match_id,
                "season": season,
                "competition": "Premier League",
                "matchweek": np.nan,
                "date": date_str,
                "kickoff_time": row.get("Time", "15:00"),
                "home_team_id": home_code,
                "away_team_id": away_code,
                "venue": weather_row.get("Venue", EPL_STADIUMS.get(row["HomeTeam"], {}).get("venue", "Home Stadium")),
                "home_goals": h_goals,
                "away_goals": a_goals,
                "home_xg": np.nan,
                "away_xg": np.nan,
                "referee": row.get("Referee", np.nan),
                "attendance": np.nan,
                "weather_temp_c": weather_row.get("weather_temp_c", np.nan),
                "weather_rain": weather_row.get("weather_rain", np.nan),
                "weather_wind_kmh": weather_row.get("weather_wind_kmh", np.nan),
                "status": "Finished" if pd.notnull(h_goals) else "Scheduled"
            })
            
            # Odds row
            b365_h = float(row.get("B365H", np.nan))
            b365_d = float(row.get("B365D", np.nan))
            b365_a = float(row.get("B365A", np.nan))
            
            # Calculate implied probabilities if odds present
            implied_h, implied_d, implied_a = np.nan, np.nan, np.nan
            if pd.notnull(b365_h) and pd.notnull(b365_d) and pd.notnull(b365_a) and b365_h > 0 and b365_d > 0 and b365_a > 0:
                raw_prob = (1.0 / b365_h) + (1.0 / b365_d) + (1.0 / b365_a)
                implied_h = (1.0 / b365_h) / raw_prob
                implied_d = (1.0 / b365_d) / raw_prob
                implied_a = (1.0 / b365_a) / raw_prob
                
            odds_list.append({
                "match_id": match_id,
                "bookmaker": "Bet365",
                "home_odds": b365_h,
                "draw_odds": b365_d,
                "away_odds": b365_a,
                "over_2_5_odds": float(row.get("B365>2.5", np.nan)),
                "under_2_5_odds": float(row.get("B365<2.5", np.nan)),
                "asian_handicap_line": np.nan,
                "asian_handicap_home_odds": np.nan,
                "asian_handicap_away_odds": np.nan,
                "implied_home_prob": implied_h,
                "implied_draw_prob": implied_d,
                "implied_away_prob": implied_a
            })

    matches_df = pd.DataFrame(matches_list).drop_duplicates(subset=["match_id"])
    
    # Merge Understat xG into matches_df if available
    und_path = RAW_STATS_DIR / "understat_matches_raw.csv"
    if und_path.exists():
        try:
            und_df = pd.read_csv(und_path)
            und_df["date_str"] = pd.to_datetime(und_df["date"]).dt.strftime("%Y-%m-%d")
            und_df["h_code"] = und_df["home_team"].apply(resolve_team_id)
            und_df["a_code"] = und_df["away_team"].apply(resolve_team_id)
            
            # Merge on date, home_team_id, away_team_id
            merged = pd.merge(
                matches_df,
                und_df[["date_str", "h_code", "a_code", "home_xg", "away_xg"]],
                left_on=["date", "home_team_id", "away_team_id"],
                right_on=["date_str", "h_code", "a_code"],
                how="left",
                suffixes=("", "_und")
            )
            matches_df["home_xg"] = merged["home_xg_und"].combine_first(matches_df["home_xg"])
            matches_df["away_xg"] = merged["away_xg_und"].combine_first(matches_df["away_xg"])
            print(f"  Enriched matches.csv with Understat xG (populated {matches_df['home_xg'].notnull().sum()}/{len(matches_df)} xG values)")
        except Exception as e:
            print(f"Notice merging understat match xG: {e}")
            
    # Calculate matchweek per season by chronological ordering of team games
    if not matches_df.empty:
        matches_df["date_dt"] = pd.to_datetime(matches_df["date"])
        matches_df = matches_df.sort_values(by=["season", "date_dt"]).reset_index(drop=True)
        # Assign matchweek dynamically per season
        matchweeks = []
        for season, group in matches_df.groupby("season"):
            # Group into 38 matchweeks by date chunks of 10 matches
            group_sorted = group.sort_values(by="date_dt")
            mw_vals = (np.arange(len(group_sorted)) // 10) + 1
            # Cap at 38
            mw_vals = np.clip(mw_vals, 1, 38)
            matches_df.loc[group_sorted.index, "matchweek"] = mw_vals
        matches_df = matches_df.drop(columns=["date_dt"])

    matches_df.to_csv(PROCESSED_DIR / "matches.csv", index=False)
    print(f"2. Saved matches.csv ({len(matches_df)} rows)")

    odds_df = pd.DataFrame(odds_list).drop_duplicates(subset=["match_id"])
    odds_df.to_csv(PROCESSED_DIR / "odds.csv", index=False)
    print(f"3. Saved odds.csv ({len(odds_df)} rows)")

    # 4. PLAYERS TABLE & AVAILABILITY TABLE (from FPL)
    fpl_p_path = RAW_AVAILABILITY_DIR / "fpl_players_raw.csv"
    fpl_a_path = RAW_AVAILABILITY_DIR / "fpl_availability_raw.csv"
    fpl_t_path = RAW_AVAILABILITY_DIR / "fpl_teams_raw.csv"
    
    fpl_team_code_map = {}
    if fpl_t_path.exists():
        raw_fpl_teams = pd.read_csv(fpl_t_path)
        fpl_team_code_map = dict(zip(raw_fpl_teams["id"], raw_fpl_teams["name"].apply(resolve_team_id)))
    
    players_list = []
    availability_list = []
    
    if fpl_p_path.exists():
        raw_fpl_players = pd.read_csv(fpl_p_path)
        # Element types mapping
        pos_map = {1: ("GK", "GK"), 2: ("DEF", "CB/FB"), 3: ("MID", "CM/AM"), 4: ("FWD", "ST")}
        
        for idx, row in raw_fpl_players.iterrows():
            p_id = f"FPL_{row['id']}"
            p_name = f"{row.get('first_name', '')} {row.get('second_name', '')}".strip() or str(row.get("web_name", ""))
            elem_type = row.get("element_type", 3)
            pos_group, detailed_pos = pos_map.get(elem_type, ("MID", "CM"))
            
            # Current team code lookup
            raw_t_id = row.get("team", np.nan)
            team_id = fpl_team_code_map.get(raw_t_id, resolve_team_id(str(raw_t_id)))
            
            # Set piece role determination
            roles = []
            if pd.notnull(row.get("penalties_order")) and float(row["penalties_order"]) <= 2:
                roles.append("Penalty Taker")
            if pd.notnull(row.get("direct_freekicks_order")) and float(row["direct_freekicks_order"]) <= 3:
                roles.append("Free-Kick Taker")
            if pd.notnull(row.get("corners_and_indirect_freekicks_order")) and float(row["corners_and_indirect_freekicks_order"]) <= 3:
                roles.append("Corner Taker")
            set_piece_role = ", ".join(roles) if roles else np.nan
            
            players_list.append({
                "player_id": p_id,
                "player_name": p_name,
                "date_of_birth": np.nan,
                "age": np.nan,
                "height_cm": np.nan,
                "primary_position": pos_group,
                "detailed_position": detailed_pos,
                "preferred_foot": np.nan,
                "current_team_id": team_id,
                "market_value": float(row.get("now_cost", 0)) / 10.0,
                "is_captain": False,
                "set_piece_role": set_piece_role
            })
            
            # Availability status
            status_str = str(row.get("status", "a"))
            status_desc = "fit" if status_str == "a" else ("injured" if status_str == "i" else ("suspended" if status_str == "s" else "doubtful"))
            
            availability_list.append({
                "player_id": p_id,
                "date": pd.Timestamp.now().strftime("%Y-%m-%d"),
                "status": status_desc,
                "injury_type": str(row.get("news", "")) if pd.notnull(row.get("news")) else np.nan,
                "expected_return_date": np.nan,
                "days_absent": np.nan,
                "matches_missed": np.nan,
                "suspension_risk": status_str == "s",
                "source": "Official FPL API"
            })
            
    players_df = pd.DataFrame(players_list).drop_duplicates(subset=["player_id"])
    players_df.to_csv(PROCESSED_DIR / "players.csv", index=False)
    print(f"4. Saved players.csv ({len(players_df)} rows)")

    # Update squad_market_value in teams.csv by summing player prices
    if not players_df.empty:
        team_vals = players_df.groupby("current_team_id")["market_value"].sum().to_dict()
        teams_df["squad_market_value"] = teams_df["team_id"].map(team_vals).fillna(0.0).round(2)
        teams_df.to_csv(PROCESSED_DIR / "teams.csv", index=False)
        print(f"  Enriched teams.csv squad market values")

    availability_df = pd.DataFrame(availability_list)
    availability_df.to_csv(PROCESSED_DIR / "availability.csv", index=False)
    print(f"5. Saved availability.csv ({len(availability_df)} rows)")

    # 5. PLAYER MATCH STATS, LINEUPS & LABELS (from Understat 55,174 match logs + FPL history)
    und_logs_path = RAW_STATS_DIR / "understat_player_match_logs_raw.csv"
    p_stats_list = []
    lineups_list = []
    match_labels_list = []
    player_labels_list = []

    if und_logs_path.exists():
        und_p_df = pd.read_csv(und_logs_path)
        print(f"Processing {len(und_p_df)} granular match-by-match player logs...")
        
        for idx, row in und_p_df.iterrows():
            p_id = f"UND_{row['player_id']}"
            g_id = f"M_{row['game_id']}"
            team_code = resolve_team_id(str(row.get("team", "")))
            
            minutes = int(row.get("minutes", 0) or 0)
            position = str(row.get("position", "Sub"))
            starts = position != "Sub" and minutes > 0
            
            goals = int(row.get("goals", 0) or 0)
            assists = int(row.get("assists", 0) or 0)
            shots = int(row.get("shots", 0) or 0)
            key_passes = int(row.get("key_passes", 0) or 0)
            observed = observed_understat_counts(row)
            yellows, reds = observed["yellow_cards"], observed["red_cards"]
            shot_proxy = int(shots * 0.4) if pd.isna(observed["shots_on_target"]) else 0
            xg = float(row.get("xg", 0.0) or 0.0)
            xa = float(row.get("xa", 0.0) or 0.0)
            
            row_dict = {
                "minutes_played": minutes,
                "goals": goals,
                "assists": assists,
                "shots_on_target": observed["shots_on_target"],
                "shot_activity_proxy": shot_proxy,
                "key_passes": key_passes,
                "yellow_cards": yellows,
                "red_cards": reds,
                "position": position
            }
            score = calculate_performance_score(row_dict)
            pm_id = f"PM_{g_id}_{p_id}"
            
            p_stats_list.append({
                "player_match_id": pm_id,
                "match_id": g_id,
                "player_id": p_id,
                "team_id": team_code,
                "opponent_team_id": np.nan,
                "home_or_away": "home" if "home" in str(row.get("game", "")).lower() else "away",
                "position": position,
                "minutes_played": minutes,
                "starts": starts,
                "goals": goals,
                "assists": assists,
                "xg": xg,
                "xa": xa,
                "shots": shots,
                "shots_on_target": observed["shots_on_target"],
                "shot_activity_proxy": shot_proxy,
                "key_passes": key_passes,
                "passes_attempted": np.nan,
                "passes_completed": np.nan,
                "progressive_passes": np.nan,
                "progressive_carries": np.nan,
                "successful_dribbles": np.nan,
                "touches": np.nan,
                "touches_in_attacking_box": np.nan,
                "tackles": np.nan,
                "interceptions": np.nan,
                "clearances": np.nan,
                "duels_won": np.nan,
                "aerials_won": np.nan,
                "fouls_committed": np.nan,
                "fouls_drawn": np.nan,
                "yellow_cards": yellows,
                "red_cards": reds,
                "penalties_won": np.nan,
                "penalties_conceded": np.nan,
                "penalties_scored": np.nan,
                "penalties_missed": np.nan,
                "rating": np.nan,
                "performance_score": score,
                "performance_score_source": "derived_legacy_index",
                "performance_score_uses_shot_proxy": pd.isna(observed["shots_on_target"])
            })
            
            # Lineups
            lineups_list.append({
                "match_id": g_id,
                "player_id": p_id,
                "team_id": team_code,
                "is_starter": starts,
                "is_bench": minutes > 0 and not starts,
                "formation_slot": position,
                "subbed_in_minute": np.nan,
                "subbed_out_minute": np.nan
            })
            
            # Player Labels
            player_labels_list.append({
                "match_id": g_id,
                "player_id": p_id,
                "plays_label": minutes > 0,
                "minutes_label": minutes,
                "performance_label": score,
                "goal_involvement_label": (goals + assists) > 0,
                "high_performance_label": score >= 5.0
            })

    player_match_stats_df = pd.DataFrame(p_stats_list)
    player_match_stats_df.to_csv(PROCESSED_DIR / "player_match_stats.csv", index=False)
    print(f"6. Saved player_match_stats.csv ({len(player_match_stats_df)} rows)")

    lineups_df = pd.DataFrame(lineups_list)
    lineups_df.to_csv(PROCESSED_DIR / "lineups.csv", index=False)
    print(f"7. Saved lineups.csv ({len(lineups_df)} rows)")

    player_labels_df = pd.DataFrame(player_labels_list)
    player_labels_df.to_csv(PROCESSED_DIR / "player_labels.csv", index=False)
    print(f"8. Saved player_labels.csv ({len(player_labels_df)} rows)")

    # 6. MATCH LABELS
    if not matches_df.empty:
        for idx, row in matches_df.iterrows():
            h_g = row["home_goals"]
            a_g = row["away_goals"]
            
            if pd.notnull(h_g) and pd.notnull(a_g):
                h_g = int(h_g)
                a_g = int(a_g)
                res = "H" if h_g > a_g else ("A" if a_g > h_g else "D")
                diff = h_g - a_g
                total = h_g + a_g
                
                match_labels_list.append({
                    "match_id": row["match_id"],
                    "result_label": res,
                    "goal_difference_label": diff,
                    "total_goals_label": total,
                    "over_2_5_label": total > 2.5
                })
                
    match_labels_df = pd.DataFrame(match_labels_list)
    match_labels_df.to_csv(PROCESSED_DIR / "match_labels.csv", index=False)
    print(f"9. Saved match_labels.csv ({len(match_labels_df)} rows)")

    # Also build SQLite database export for fast relational querying
    db_path = PROCESSED_DIR / "football_pred.db"
    conn = sqlite3.connect(db_path)
    teams_df.to_sql("teams", conn, if_exists="replace", index=False)
    matches_df.to_sql("matches", conn, if_exists="replace", index=False)
    odds_df.to_sql("odds", conn, if_exists="replace", index=False)
    players_df.to_sql("players", conn, if_exists="replace", index=False)
    availability_df.to_sql("availability", conn, if_exists="replace", index=False)
    if not player_match_stats_df.empty:
        player_match_stats_df.to_sql("player_match_stats", conn, if_exists="replace", index=False)
    if not lineups_df.empty:
        lineups_df.to_sql("lineups", conn, if_exists="replace", index=False)
    if not match_labels_df.empty:
        match_labels_df.to_sql("match_labels", conn, if_exists="replace", index=False)
    if not player_labels_df.empty:
        player_labels_df.to_sql("player_labels", conn, if_exists="replace", index=False)
    conn.close()
    print(f"=== Exported relational database to {db_path} ===")

if __name__ == "__main__":
    build_schema_tables()
