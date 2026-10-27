"""
src/data_collection/update_pipeline.py
======================================
Automated Delta Data Ingestion & Daily Pipeline Orchestrator.

Key design principles:
1. Verified source freshness:
   HTTP HEAD validators are checked against hashes of downloaded files.
   Missing validators trigger a refresh; network failures never mean up to date.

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
import json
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
from src.data_collection.football_data_fetcher import fetch_football_data, parse_and_combine_football_data, remote_matches_cache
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
            "missing_games_estimate": None,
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
    remote_headers = {}
    try:
        res = requests.head(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10, allow_redirects=True)
        if res.status_code == 200:
            remote_modified = res.headers.get("Last-Modified")
            remote_headers = res.headers
        else:
            raise RuntimeError(f"HTTP {res.status_code}")
    except Exception as e:
        return {"status": "REMOTE_UNVERIFIED", "missing_seasons": [], "latest_db_date": str(latest_date),
                "reason": f"Could not verify {url}: {e}"}

    # Check which seasons are missing from raw directory
    missing_seasons = []
    for s_name, s_code in FOOTBALL_DATA_SEASONS.items():
        s_path = RAW_FOOTBALL_DATA_DIR / f"E0_{s_code}.csv"
        if not s_path.exists():
            missing_seasons.append(s_name)

    # If all season files exist, check if the active season has new matches
    if not missing_seasons:
        if not remote_matches_cache(active_local_path, remote_headers):
            return {"status": "DELTA_DETECTED", "missing_games_estimate": None,
                    "missing_seasons": [active_season_name], "latest_db_date": str(latest_date),
                    "reason": "Remote validators changed, are missing, or cache has not been verified."}
        if active_local_path.exists():
            try:
                active_df = pd.read_csv(active_local_path).dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="any").copy()
                active_df["dt"] = pd.to_datetime(active_df["Date"], dayfirst=True, errors="coerce")
                active_max_date = active_df["dt"].dropna().max().date() if not active_df["dt"].dropna().empty else None
                
                # If the latest match in database is >= latest finished match on football-data
                if active_max_date and active_max_date <= latest_date:
                    from src.data_collection.data_quality import coverage_report
                    quality = coverage_report()
                    if quality.get("missing_player_matches", 0) or quality.get("missing_xg_matches", 0):
                        return {"status": "DELTA_DETECTED", "missing_games_estimate": None,
                                "missing_seasons": [active_season_name], "latest_db_date": str(latest_date),
                                "reason": "Results cache unchanged but player/xG coverage is incomplete."}
                    return {
                        "status": "SOURCE_GAP" if not quality["processed_data_complete"] else "UP_TO_DATE",
                        "missing_games_estimate": 0,
                        "missing_seasons": [],
                        "latest_db_date": str(latest_date),
                        "days_since_latest_match": days_diff,
                        "reason": f"Processed results match the HTTP-verified Football-Data cache ({active_max_date}); coverage is reported separately."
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
        "missing_games_estimate": None,
        "missing_seasons": missing_seasons,
        "latest_db_date": str(latest_date),
        "days_since_latest_match": days_diff,
        "reason": f"Missing seasons/fixtures detected: {missing_seasons}"
    }

def read_understat_schedule(understat, seasons: List[str]) -> pd.DataFrame:
    """Reads the schedule, refreshing soccerdata's cached league list once if it is empty.

    The cached league list pins which seasons Understat is known to have, so a
    list cached before a season began yields an empty schedule rather than an error.
    """
    def read() -> pd.DataFrame:
        schedule = understat.read_schedule()
        return schedule.reset_index() if isinstance(schedule.index, pd.MultiIndex) else schedule

    schedule = read()
    if "game_id" not in schedule.columns:
        understat._read_leagues(no_cache=True)
        schedule = read()
    if "game_id" not in schedule.columns:
        raise ValueError(f"Understat returned no schedule for {seasons} even after refreshing its league list")
    return schedule


def sync_understat_delta(missing_seasons: List[str]) -> List[str]:
    """Fetches Understat match xG and player logs strictly for missing seasons. Returns a list of error strings."""
    errors: List[str] = []
    print(f"[Ingestion] Fetching Understat advanced logs for: {missing_seasons}...")
    try:
        import soccerdata as sd
        understat = sd.Understat(leagues=TARGET_LEAGUE, seasons=missing_seasons)
        
        # 1. Update Match Schedule & xG
        try:
            new_matches = read_understat_schedule(understat, missing_seasons)

            m_out = RAW_STATS_DIR / "understat_matches_raw.csv"
            if m_out.exists():
                old_m = pd.read_csv(m_out)
                comb_m = pd.concat([old_m, new_matches], ignore_index=True)
                if "game_id" in comb_m.columns:
                    comb_m = comb_m.drop_duplicates(subset=["game_id"], keep="last")
                comb_m.to_csv(m_out, index=False)
                print(f"  Enriched Understat matches (now {len(comb_m)} total rows)")
            else:
                new_matches.to_csv(m_out, index=False)
        except Exception as e:
            errors.append(f"understat schedule: {e}")

        # 2. Update Player Match Logs (failures are returned, never swallowed)
        try:
            codes = [FOOTBALL_DATA_SEASONS.get(s, s) for s in missing_seasons]
            fetch_player_logs(codes, understat=understat)
            added = merge_into_raw()
            print(f"  Understat player match logs: merged {added} new rows")
        except Exception as e:
            errors.append(f"understat player logs: {e}")

    except Exception as e:
        errors.append(f"understat module: {e}")
    return errors

def _with_live_evaluation(result, enabled):
    """Each normal ingestion/check also advances the isolated prospective ledger."""
    if enabled:
        try:
            from src.pipeline.live_evaluation import run
            result["live_evaluation"] = run()
            from src.data_collection.data_quality import source_reconciliation
            reconciliation = source_reconciliation(result["live_evaluation"]["snapshot"])
            (PROCESSED_DIR / "source_reconciliation.json").write_text(
                json.dumps(reconciliation, indent=2), encoding="utf-8")
            # The capture can discover results absent from the raw-cache check
            # above. Return the same post-capture coverage the API will display.
            from src.data_collection.data_quality import coverage_report
            result["data_quality"] = coverage_report()
            result["success"] = bool(result.get("success")) and result["data_quality"]["processed_data_complete"]
        except Exception as exc:
            result["live_evaluation"] = {"status": "blocked", "error": str(exc)}
            result["success"] = False
            print(f"[Ingestion] Prospective evaluation blocked: {exc}")
    return result


def _run_ingestion_pipeline(force: bool = False, evaluate_live: bool = True) -> Dict[str, Any]:
    """
    Main orchestration entry point:
    1. Checks delta.
    2. Reuses verified result files and checks player/xG coverage.
    3. Rebuilds changed data, then advances the isolated live evaluation ledger.
    """
    print("\n=======================================================")
    print("   PREMIER LEAGUE AUTOMATED DELTA INGESTION PIPELINE   ")
    print("=======================================================")
    start_time = time.time()
    
    delta = check_for_missing_data()
    print(f"[Ingestion Check] Status: {delta['status']}")
    print(f"  Latest DB Date: {delta['latest_db_date']}")
    print(f"  Reason: {delta['reason']}")
    
    from src.data_collection.data_quality import coverage_report
    if delta["status"] == "REMOTE_UNVERIFIED" and not force:
        return {"success": False, "updated": False, "errors": [delta["reason"]], "data_quality": coverage_report()}
    if delta["status"] in ("UP_TO_DATE", "SOURCE_GAP") and not force:
        quality = coverage_report()
        print("\n[Ingestion] Results cache verified by HTTP headers; see data_quality for source gaps.")
        print("=======================================================\n")
        return _with_live_evaluation({
            "success": quality["processed_data_complete"],
            "updated": False,
            "message": "Results cache unchanged; HTTP HEAD used to verify it.",
            "data_quality": quality,
            "latest_db_date": delta["latest_db_date"],
            "elapsed_seconds": round(time.time() - start_time, 2)
        }, evaluate_live)

    missing_seasons = delta.get("missing_seasons", [])
    if not missing_seasons and force:
        missing_seasons = [list(FOOTBALL_DATA_SEASONS.keys())[-1]]

    print(f"\n[Ingestion Action] Commencing selective ingestion for {len(missing_seasons)} season(s): {missing_seasons}")

    # 1. Selective Football-Data download
    fetch_football_data(force_all=force, target_seasons=missing_seasons)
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

    quality = coverage_report()
    return _with_live_evaluation({
        "success": not ingestion_errors and quality["processed_data_complete"],
        "data_quality": quality,
        "errors": ingestion_errors,
        "updated": True,
        "total_matches": new_info["total_matches"],
        "latest_db_date": str(new_info["latest_date"]),
        "elapsed_seconds": elapsed
    }, evaluate_live)

def run_ingestion_pipeline(force: bool = False, evaluate_live: bool = True) -> Dict[str, Any]:
    """Persist the real ingestion run time separately from result/coverage dates."""
    path = PROCESSED_DIR / "ingestion_status.json"
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    state = {"started_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
             "completed_at_utc": None, "status": "running", "errors": []}

    def save():
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temp.replace(path)

    save()
    result = None
    try:
        result = _run_ingestion_pipeline(force, evaluate_live)
        quality = result.get("data_quality", {})
        state.update(status="complete" if result.get("success") else "incomplete",
                     latest_result_date=result.get("latest_db_date"),
                     updated=bool(result.get("updated")), errors=result.get("errors", []),
                     source_gap_matches=quality.get("understat_results_not_in_processed"))
        if result.get("live_evaluation", {}).get("status") == "blocked":
            state["errors"].append(result["live_evaluation"]["error"])
        return result
    except Exception as exc:
        state.update(status="failed", errors=[str(exc)])
        raise
    finally:
        state["completed_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        save()
        if result is not None and "data_quality" in result:
            result["data_quality"]["last_ingestion"] = dict(state)
        print(f"[Ingestion Summary] Checked: {state['completed_at_utc']}")
        print(f"  Status: {state['status'].upper()}; latest processed result: {state.get('latest_result_date', 'unknown')}")
        if state.get("source_gap_matches"):
            print(f"  {state['source_gap_matches']} Understat results are not in the processed dataset; source confirmation is pending.")


if __name__ == "__main__":
    force_run = "--force" in sys.argv
    outcome = run_ingestion_pipeline(force=force_run, evaluate_live="--no-live-evaluation" not in sys.argv)
    print(json.dumps(outcome, indent=2, default=str))
    sys.exit(0 if outcome.get("success") else 2)
