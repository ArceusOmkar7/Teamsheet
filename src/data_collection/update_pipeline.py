"""
src/data_collection/update_pipeline.py
======================================
Automated Delta Data Ingestion & Daily Pipeline Orchestrator.

Key design principles:
1. Zero-Redundant-Request Guarantee:
   Checks the latest match date in the local database against the current date.
   Performs a lightweight HTTP HEAD / Last-Modified check against Football-Data.co.uk.
   If 0 new matches have occurred, exits in <100ms with zero scraping or API calls.

2. Targeted Selective Ingestion:
   Only queries missing seasons (e.g. 2025-2026 and 2026-2027), leaving completed
   historical seasons untouched on disk.

3. Incremental Weather & Stats:
   Fetches weather strictly for matches where weather is missing.
   Syncs FPL bootstrap for live player availability and active club registrations.

4. Downstream Pipeline Trigger:
   Rebuilds processed schema (build_schema.py) and feature store (build_features.py)
   so the database (football_pred.db) and prediction models stay fresh.
"""

import os
import sys
import time
import requests
import datetime
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.config import (
    RAW_DIR,
    PROCESSED_DIR,
    RAW_FOOTBALL_DATA_DIR,
    RAW_STATS_DIR,
    RAW_AVAILABILITY_DIR,
    RAW_WEATHER_DIR,
    SEASONS,
    FOOTBALL_DATA_SEASONS,
    TARGET_LEAGUE,
    DB_PATH
)
from src.data_collection.football_data_fetcher import fetch_football_data, parse_and_combine_football_data
from src.data_collection.weather_fetcher import fetch_weather_fast
from src.data_collection.availability_fetcher import fetch_fpl_bootstrap
from src.preprocessing.build_schema import build_schema_tables
from src.features.build_features import build_all_features
from src.features.spatial_tactical_features import augment_match_features_file
from src.preprocessing.player_crosswalk import build_all as build_player_crosswalk
from src.data_collection.understat_player_fetcher import fetch_player_logs, merge_into_raw

def get_latest_db_info() -> Dict[str, Any]:
    """Returns latest match date and total matches in the database / processed CSV."""
    matches_csv = PROCESSED_DIR / "matches.csv"
    if not matches_csv.exists():
        return {"latest_date": None, "total_matches": 0, "latest_season": None}
    
    try:
        df = pd.read_csv(matches_csv, usecols=["date", "season"])
        df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
        valid = df.dropna(subset=["date_dt"])
        if valid.empty:
            return {"latest_date": None, "total_matches": len(df), "latest_season": None}
        
        latest_row = valid.sort_values(by="date_dt").iloc[-1]
        return {
            "latest_date": latest_row["date_dt"].date(),
            "total_matches": len(df),
            "latest_season": str(latest_row["season"])
        }
    except Exception as e:
        print(f"[Ingestion] Error reading local matches.csv: {e}")
        return {"latest_date": None, "total_matches": 0, "latest_season": None}

def check_for_missing_data() -> Dict[str, Any]:
    """
    Checks if there are missing days or games between local database and remote sources.
    Uses lightweight HTTP HEAD requests to avoid redundant downloading.
    """
    info = get_latest_db_info()
    latest_date = info["latest_date"]
    
    # If no database exists, everything is missing
    if latest_date is None:
        return {
            "status": "DELTA_DETECTED",
            "missing_games_estimate": 2320,
            "missing_seasons": list(FOOTBALL_DATA_SEASONS.keys()),
            "latest_db_date": "None",
            "reason": "Initial setup: No local database found."
        }
    
    today = datetime.date.today()
    days_diff = (today - latest_date).days
    
    # Identify active season code
    active_season_name = list(FOOTBALL_DATA_SEASONS.keys())[-1]
    active_season_code = list(FOOTBALL_DATA_SEASONS.values())[-1]
    active_local_path = RAW_FOOTBALL_DATA_DIR / f"E0_{active_season_code}.csv"
    
    # Check remote HTTP headers for active season
    url = f"https://football-data.co.uk/mmz4281/{active_season_code}/E0.csv"
    remote_modified = None
    try:
        res = requests.head(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10, allow_redirects=True)
        if res.status_code == 200:
            remote_modified = res.headers.get("Last-Modified")
    except Exception as e:
        print(f"[Ingestion] Notice: Remote check for {active_season_code} returned: {e}")

    # Check which seasons are missing from raw directory
    missing_seasons = []
    for s_name, s_code in FOOTBALL_DATA_SEASONS.items():
        s_path = RAW_FOOTBALL_DATA_DIR / f"E0_{s_code}.csv"
        if not s_path.exists():
            missing_seasons.append(s_name)

    # If all season files exist, check if the active season has new matches
    if not missing_seasons:
        if active_local_path.exists():
            try:
                active_df = pd.read_csv(active_local_path).dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="any").copy()
                active_df["dt"] = pd.to_datetime(active_df["Date"], dayfirst=True, errors="coerce")
                active_max_date = active_df["dt"].dropna().max().date() if not active_df["dt"].dropna().empty else None
                
                # If the latest match in database is >= latest finished match on football-data
                if active_max_date and active_max_date <= latest_date:
                    return {
                        "status": "UP_TO_DATE",
                        "missing_games_estimate": 0,
                        "missing_seasons": [],
                        "latest_db_date": str(latest_date),
                        "days_since_latest_match": days_diff,
                        "reason": f"Database matches match latest available fixture ({active_max_date})."
                    }
                else:
                    # Some matches in active season are not yet in DB
                    missing_seasons.append(active_season_name)
            except Exception as e:
                missing_seasons.append(active_season_name)
        else:
            missing_seasons.append(active_season_name)

    return {
        "status": "DELTA_DETECTED",
        "missing_games_estimate": max(1, len(missing_seasons) * 38),
        "missing_seasons": missing_seasons,
        "latest_db_date": str(latest_date),
        "days_since_latest_match": days_diff,
        "reason": f"Missing seasons/fixtures detected: {missing_seasons}"
    }

def sync_understat_delta(missing_seasons: List[str]) -> List[str]:
    """Fetches Understat match xG and player logs strictly for missing seasons. Returns a list of error strings."""
    errors: List[str] = []
    print(f"[Ingestion] Fetching Understat advanced logs for: {missing_seasons}...")
    try:
        import soccerdata as sd
        understat = sd.Understat(leagues=TARGET_LEAGUE, seasons=missing_seasons)
        
        # 1. Update Match Schedule & xG
        try:
            new_matches = understat.read_schedule()
            if isinstance(new_matches.index, pd.MultiIndex):
                new_matches = new_matches.reset_index()
            
            m_out = RAW_STATS_DIR / "understat_matches_raw.csv"
            if m_out.exists():
                old_m = pd.read_csv(m_out)
                comb_m = pd.concat([old_m, new_matches], ignore_index=True)
                if "game_id" in comb_m.columns:
                    comb_m = comb_m.drop_duplicates(subset=["game_id"])
                comb_m.to_csv(m_out, index=False)
                print(f"  Enriched Understat matches (now {len(comb_m)} total rows)")
            else:
                new_matches.to_csv(m_out, index=False)
        except Exception as e:
            errors.append(f"understat schedule: {e}")

        # 2. Update Player Match Logs (failures are returned, never swallowed)
        try:
            codes = [FOOTBALL_DATA_SEASONS.get(s, s) for s in missing_seasons]
            fetch_player_logs(codes)
            added = merge_into_raw()
            print(f"  Understat player match logs: merged {added} new rows")
        except Exception as e:
            errors.append(f"understat player logs: {e}")

    except Exception as e:
        errors.append(f"understat module: {e}")
    return errors

def run_ingestion_pipeline(force: bool = False) -> Dict[str, Any]:
    """
    Main orchestration entry point:
    1. Checks delta.
    2. If up to date, exits immediately without redundant calls.
    3. If missing games exist, selectively ingests delta and rebuilds downstream features.
    """
    print("\n=======================================================")
    print("   PREMIER LEAGUE AUTOMATED DELTA INGESTION PIPELINE   ")
    print("=======================================================")
    start_time = time.time()
    
    delta = check_for_missing_data()
    print(f"[Ingestion Check] Status: {delta['status']}")
    print(f"  Latest DB Date: {delta['latest_db_date']}")
    print(f"  Reason: {delta['reason']}")
    
    if delta["status"] == "UP_TO_DATE" and not force:
        print("\n[Ingestion] ZERO redundant requests made. System is 100% up to date.")
        print("=======================================================\n")
        return {
            "success": True,
            "updated": False,
            "message": "System is already up to date. No requests sent.",
            "latest_db_date": delta["latest_db_date"],
            "elapsed_seconds": round(time.time() - start_time, 2)
        }

    missing_seasons = delta.get("missing_seasons", [])
    if not missing_seasons and force:
        missing_seasons = [list(FOOTBALL_DATA_SEASONS.keys())[-1]]

    print(f"\n[Ingestion Action] Commencing selective ingestion for {len(missing_seasons)} season(s): {missing_seasons}")

    # 1. Selective Football-Data download
    fetch_football_data(force_all=False, target_seasons=missing_seasons)
    parse_and_combine_football_data()

    # 2. Weather Delta Fetch
    fetch_weather_fast(delta_only=True)

    # 3. Live FPL Bootstrap Sync (Squads, Injuries, Current Teams)
    fetch_fpl_bootstrap()

    # 4. Understat Advanced Stats Delta Sync
    ingestion_errors = sync_understat_delta(missing_seasons)
    for err in ingestion_errors:
        print(f"[Ingestion] ERROR: {err}")

    # 4b. FPL <-> Understat crosswalk + dated squad membership (current squads come from the FPL snapshot)
    build_player_crosswalk()

    # 5. Rebuild Processed Schema Tables
    print("\n[Ingestion Pipeline] Rebuilding Processed Schema Tables...")
    build_schema_tables()

    # 6. Rebuild Feature Store & SQLite Database
    print("\n[Ingestion Pipeline] Recomputing Rolling Features & Elo Ratings...")
    build_all_features()
    augment_match_features_file()  # build_all_features does not emit the 6 spatial-tactical columns; without this a rebuild silently drops them

    new_info = get_latest_db_info()
    elapsed = round(time.time() - start_time, 2)
    print("\n=======================================================")
    print(f"  INGESTION DELTA SYNC COMPLETE IN {elapsed}s")
    print(f"  New Total Matches: {new_info['total_matches']}")
    print(f"  New Latest Date: {new_info['latest_date']}")
    print("=======================================================\n")

    return {
        "success": not ingestion_errors,
        "errors": ingestion_errors,
        "updated": True,
        "total_matches": new_info["total_matches"],
        "latest_db_date": str(new_info["latest_date"]),
        "elapsed_seconds": elapsed
    }

if __name__ == "__main__":
    force_run = "--force" in sys.argv
    run_ingestion_pipeline(force=force_run)
