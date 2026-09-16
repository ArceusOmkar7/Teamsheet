"""
src/features/team_features.py
==============================
Team-Level Rolling Feature Engineering.

Computes per-team per-match rolling statistics across the last 5 matches,
split by venue (home/away), with cold-start Bayesian priors for early-season
matches where insufficient history exists.

Key outputs (per team, per match — 3,800 rows for 1,900 matches):
  points_last_5           — points accumulated in last 5 matches (0–15)
  goals_scored_last_5     — total goals scored (form attack proxy)
  goals_conceded_last_5   — total goals conceded (form defense proxy)
  xg_for_last_5           — expected goals for (quality of chances created)
  xg_against_last_5       — expected goals against (quality of chances conceded)
  xg_diff_last_5          — xG for minus xG against (dominance indicator)
  shots_for_last_5        — total shots on/off target
  clean_sheets_last_5     — number of clean sheets
  venue_points_last_5     — points specifically in home or away fixtures
  venue_xg_diff_last_5    — xG diff in home or away context
  rest_days               — days since last match (fatigue proxy)
  matches_last_7_days     — fixture congestion over 1-week window
  matches_last_14_days    — fixture congestion over 2-week window

Cold-Start Priors (used when k < 5 past matches exist):
  DEFAULT_PRIOR_POINTS = 1.35 pts/match  (league average ~51 pts/season)
  DEFAULT_PRIOR_XG     = 1.40 xG/match   (league average 2.80 total xG/match)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from src.utils.config import RAW_FOOTBALL_DATA_DIR
from src.preprocessing.entity_resolver import resolve_team_id

# ==============================================================================
# HISTORICAL LEAGUE BASELINE PRIORS (Time-Aware Cold-Start Regularization)
# Initial standard football priors for Season 1 (2020/21):
# E[pts] = (1 - 0.23) * 1.5 + 0.23 * 1.0 = 1.385 (~51 pts/season)
# E[goals] = 2.80 / 2 = 1.40 goals/team/match
# E[xG] = 2.80 / 2 = 1.40 xG/team/match
# E[shots] = 25.0 / 2 = 12.5 shots/team/match
# ==============================================================================
DEFAULT_PRIOR_POINTS = 1.35
DEFAULT_PRIOR_GOALS = 1.45
DEFAULT_PRIOR_XG = 1.40
DEFAULT_PRIOR_SHOTS = 12.5

LEAGUE_AVG_POINTS_PER_MATCH = DEFAULT_PRIOR_POINTS
LEAGUE_AVG_GOALS_PER_MATCH = DEFAULT_PRIOR_GOALS
LEAGUE_AVG_XG_PER_MATCH = DEFAULT_PRIOR_XG
LEAGUE_AVG_SHOTS_PER_MATCH = DEFAULT_PRIOR_SHOTS

def extract_team_match_events(matches_df: pd.DataFrame) -> pd.DataFrame:
    """
    Transforms match rows into team-level match rows (3,800 records for 1,900 matches),
    enriching with shot volume from combined_football_data if available.
    """
    df = matches_df.copy()
    df["date_dt"] = pd.to_datetime(df["date"])
    
    # Load shots if available with specific usecols
    fb_path = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
    shots_map = {}
    if fb_path.exists():
        try:
            fb_df = pd.read_csv(fb_path, usecols=lambda c: c in ["Date", "HomeTeam", "AwayTeam", "HS", "AS", "HST", "AST"]).copy()
            fb_df["date_str"] = pd.to_datetime(fb_df["Date"], dayfirst=True, errors="coerce").dt.strftime("%Y-%m-%d")
            fb_df["h_code"] = [resolve_team_id(x) for x in fb_df["HomeTeam"]]
            fb_df["a_code"] = [resolve_team_id(x) for x in fb_df["AwayTeam"]]
            for _, r in fb_df.iterrows():
                k = (r["date_str"], r["h_code"], r["a_code"])
                shots_map[k] = {
                    "home_shots": r.get("HS", np.nan),
                    "away_shots": r.get("AS", np.nan),
                    "home_sot": r.get("HST", np.nan),
                    "away_sot": r.get("AST", np.nan)
                }
        except Exception as e:
            print(f"Notice loading shots: {e}")

    team_events = []
    for _, row in df.iterrows():
        m_id = row["match_id"]
        date_dt = row["date_dt"]
        season = row["season"]
        mw = row.get("matchweek", 1)
        h_team = row["home_team_id"]
        a_team = row["away_team_id"]
        h_goals = row.get("home_goals", 0) or 0
        a_goals = row.get("away_goals", 0) or 0
        h_xg = row.get("home_xg", 0.0) or 0.0
        a_xg = row.get("away_xg", 0.0) or 0.0
        
        shots = shots_map.get((row["date"], h_team, a_team), {})
        h_shots = shots.get("home_shots", np.nan)
        a_shots = shots.get("away_shots", np.nan)
        if pd.isnull(h_shots):
            h_shots = LEAGUE_AVG_SHOTS_PER_MATCH
        if pd.isnull(a_shots):
            a_shots = LEAGUE_AVG_SHOTS_PER_MATCH

        # Points
        if h_goals > a_goals:
            h_pts, a_pts = 3, 0
        elif h_goals == a_goals:
            h_pts, a_pts = 1, 1
        else:
            h_pts, a_pts = 0, 3

        # Home team perspective
        team_events.append({
            "match_id": m_id,
            "date_dt": date_dt,
            "season": season,
            "matchweek": mw,
            "team_id": h_team,
            "opp_team_id": a_team,
            "is_home": 1,
            "goals_for": h_goals,
            "goals_against": a_goals,
            "xg_for": h_xg,
            "xg_against": a_xg,
            "shots_for": float(h_shots),
            "shots_against": float(a_shots),
            "points": h_pts,
            "clean_sheet": 1 if a_goals == 0 else 0
        })

        # Away team perspective
        team_events.append({
            "match_id": m_id,
            "date_dt": date_dt,
            "season": season,
            "matchweek": mw,
            "team_id": a_team,
            "opp_team_id": h_team,
            "is_home": 0,
            "goals_for": a_goals,
            "goals_against": h_goals,
            "xg_for": a_xg,
            "xg_against": h_xg,
            "shots_for": float(a_shots),
            "shots_against": float(h_shots),
            "points": a_pts,
            "clean_sheet": 1 if h_goals == 0 else 0
        })

    events_df = pd.DataFrame(team_events)
    events_df = events_df.sort_values(by=["date_dt", "match_id"]).reset_index(drop=True)
    return events_df

def compute_team_features(matches_df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes pre-match rolling form, rest days, congestion, and cold-start regularized features
    strictly using historical data (shift(1) before kickoff).
    """
    events_df = extract_team_match_events(matches_df)
    
    feature_rows = []
    
    # Process team by team chronologically
    for team_id, group in events_df.groupby("team_id"):
        group = group.sort_values(by="date_dt").reset_index(drop=True)
        n_matches = len(group)
        
        for i in range(n_matches):
            current_match = group.iloc[i]
            m_id = current_match["match_id"]
            curr_date = current_match["date_dt"]
            is_home = current_match["is_home"]
            
            # Prior matches strictly before today
            past_all = group.iloc[:i]
            past_venue = past_all[past_all["is_home"] == is_home]
            
            # 1. Rest days & congestion
            if len(past_all) > 0:
                last_match_date = past_all.iloc[-1]["date_dt"]
                rest_days = (curr_date - last_match_date).days
                # Days since match within season (cap off-season rest at 30 days)
                rest_days = min(rest_days, 30)
                
                # Fixture congestion
                m_7d = past_all[past_all["date_dt"] >= (curr_date - pd.Timedelta(days=7))]
                m_14d = past_all[past_all["date_dt"] >= (curr_date - pd.Timedelta(days=14))]
                matches_7d = len(m_7d)
                matches_14d = len(m_14d)
            else:
                rest_days = 30
                matches_7d = 0
                matches_14d = 0
                
            # 2. Rolling last 5 matches with Bayesian cold-start shrinkage
            k = min(len(past_all), 5)
            if k > 0:
                last_5 = past_all.tail(k)
                raw_pts = last_5["points"].sum()
                raw_gf = last_5["goals_for"].sum()
                raw_ga = last_5["goals_against"].sum()
                raw_xgf = last_5["xg_for"].sum()
                raw_xga = last_5["xg_against"].sum()
                raw_sf = last_5["shots_for"].sum()
                raw_sa = last_5["shots_against"].sum()
                raw_cs = last_5["clean_sheet"].sum()
                
                # Shrinkage towards league average if k < 5
                pts_last_5 = round(raw_pts + (5 - k) * LEAGUE_AVG_POINTS_PER_MATCH, 2)
                gf_last_5 = round(raw_gf + (5 - k) * LEAGUE_AVG_GOALS_PER_MATCH, 2)
                ga_last_5 = round(raw_ga + (5 - k) * LEAGUE_AVG_GOALS_PER_MATCH, 2)
                xgf_last_5 = round(raw_xgf + (5 - k) * LEAGUE_AVG_XG_PER_MATCH, 3)
                xga_last_5 = round(raw_xga + (5 - k) * LEAGUE_AVG_XG_PER_MATCH, 3)
                sf_last_5 = round(raw_sf + (5 - k) * LEAGUE_AVG_SHOTS_PER_MATCH, 1)
                sa_last_5 = round(raw_sa + (5 - k) * LEAGUE_AVG_SHOTS_PER_MATCH, 1)
                cs_last_5 = int(raw_cs)
            else:
                # Cold start: 0 historical matches
                pts_last_5 = round(5 * LEAGUE_AVG_POINTS_PER_MATCH, 2)
                gf_last_5 = round(5 * LEAGUE_AVG_GOALS_PER_MATCH, 2)
                ga_last_5 = round(5 * LEAGUE_AVG_GOALS_PER_MATCH, 2)
                xgf_last_5 = round(5 * LEAGUE_AVG_XG_PER_MATCH, 3)
                xga_last_5 = round(5 * LEAGUE_AVG_XG_PER_MATCH, 3)
                sf_last_5 = round(5 * LEAGUE_AVG_SHOTS_PER_MATCH, 1)
                sa_last_5 = round(5 * LEAGUE_AVG_SHOTS_PER_MATCH, 1)
                cs_last_5 = 1

            gd_last_5 = round(gf_last_5 - ga_last_5, 2)
            xgd_last_5 = round(xgf_last_5 - xga_last_5, 3)
            
            # 3. Venue-specific form (last 5 home/away matches)
            kv = min(len(past_venue), 5)
            if kv > 0:
                last_5_v = past_venue.tail(kv)
                v_pts = round(last_5_v["points"].sum() + (5 - kv) * LEAGUE_AVG_POINTS_PER_MATCH, 2)
                v_gf = last_5_v["goals_for"].sum() + (5 - kv) * LEAGUE_AVG_GOALS_PER_MATCH
                v_ga = last_5_v["goals_against"].sum() + (5 - kv) * LEAGUE_AVG_GOALS_PER_MATCH
                v_xgf = last_5_v["xg_for"].sum() + (5 - kv) * LEAGUE_AVG_XG_PER_MATCH
                v_xga = last_5_v["xg_against"].sum() + (5 - kv) * LEAGUE_AVG_XG_PER_MATCH
                venue_pts_last_5 = v_pts
                venue_gd_last_5 = round(v_gf - v_ga, 2)
                venue_xgd_last_5 = round(v_xgf - v_xga, 3)
            else:
                venue_pts_last_5 = round(5 * LEAGUE_AVG_POINTS_PER_MATCH, 2)
                venue_gd_last_5 = 0.0
                venue_xgd_last_5 = 0.0

            feature_rows.append({
                "match_id": m_id,
                "team_id": team_id,
                "is_home": is_home,
                "points_last_5": pts_last_5,
                "goals_scored_last_5": gf_last_5,
                "goals_conceded_last_5": ga_last_5,
                "goal_diff_last_5": gd_last_5,
                "xg_for_last_5": xgf_last_5,
                "xg_against_last_5": xga_last_5,
                "xg_diff_last_5": xgd_last_5,
                "shots_for_last_5": sf_last_5,
                "shots_against_last_5": sa_last_5,
                "clean_sheets_last_5": cs_last_5,
                "venue_points_last_5": venue_pts_last_5,
                "venue_goal_diff_last_5": venue_gd_last_5,
                "venue_xg_diff_last_5": venue_xgd_last_5,
                "rest_days": rest_days,
                "matches_last_7_days": matches_7d,
                "matches_last_14_days": matches_14d
            })
            
    team_features_df = pd.DataFrame(feature_rows)
    return team_features_df
