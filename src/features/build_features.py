"""
src/features/build_features.py
================================
Phase 3 Feature Engineering Pipeline Orchestrator.

Reads all processed base tables from data/processed/, executes the full
feature engineering pipeline in dependency order, and writes the three
feature matrices to disk:

  Steps:
    1. compute_pre_match_elo(matches_df)        → elo_df
    2. compute_team_features(matches_df, ...)   → team_features.csv (3,800 rows)
    3. compute_player_features(pms_df, ...)     → player_features.csv (55,174 rows)
    4. compute_match_features(matches_df, ...)  → match_features.csv (1,900 rows)
    5. Write all CSVs + insert indexed tables into football_pred.db

Input files (from data/processed/):
  matches.csv, players.csv, player_match_stats.csv,
  player_labels.csv, match_labels.csv, odds.csv

Run directly:
  uv run python -m src.features.build_features
"""

import pandas as pd
import sqlite3
import time
from pathlib import Path
from src.utils.config import PROCESSED_DIR
from src.features.elo import compute_pre_match_elo
from src.features.team_features import compute_team_features
from src.features.player_features import compute_player_features
from src.features.match_features import compute_match_features

def build_all_features():
    """
    Master feature pipeline for Phase 3:
    Generates team_features.csv, player_features.csv, match_features.csv,
    and updates football_pred.db with indexed tables.
    """
    start_time = time.time()
    print("=================================================================")
    print("      EXECUTING PHASE 3: FEATURE ENGINEERING PIPELINE            ")
    print("=================================================================")
    
    # 1. Load Processed Datasets
    print("\n1. Loading Base Ingested Tables...")
    matches_df = pd.read_csv(PROCESSED_DIR / "matches.csv")
    players_df = pd.read_csv(PROCESSED_DIR / "players.csv")
    pms_df = pd.read_csv(PROCESSED_DIR / "player_match_stats.csv")
    player_labels_df = pd.read_csv(PROCESSED_DIR / "player_labels.csv")
    match_labels_df = pd.read_csv(PROCESSED_DIR / "match_labels.csv")
    odds_df = pd.read_csv(PROCESSED_DIR / "odds.csv")
    
    print(f"  Matches: {len(matches_df)} rows")
    print(f"  Player Match Logs: {len(pms_df)} rows")
    print(f"  Master Players: {len(players_df)} rows")
    
    # 2. Compute Pre-Match Dynamic Elo Ratings
    print("\n2. Computing Dynamic Pre-Match Elo Ratings...")
    elo_df = compute_pre_match_elo(matches_df)
    
    # 3. Compute Team Rolling Form & Workload Features
    print("\n3. Computing Pre-Match Team Form & Fatigue Features...")
    team_features_df = compute_team_features(matches_df)
    team_features_path = PROCESSED_DIR / "team_features.csv"
    team_features_df.to_csv(team_features_path, index=False)
    print(f"  Saved {team_features_path} ({len(team_features_df)} rows, {team_features_df.shape[1]} columns)")
    
    # 4. Compute Context-Aware Player Features
    print("\n4. Computing Context-Aware Player Features...")
    player_features_df = compute_player_features(
        pms_df=pms_df,
        matches_df=matches_df,
        players_df=players_df,
        player_labels_df=player_labels_df,
        team_features_df=team_features_df,
        elo_df=elo_df
    )
    player_features_path = PROCESSED_DIR / "player_features.csv"
    player_features_df.to_csv(player_features_path, index=False)
    quarantine = pms_df[~pms_df.player_match_id.isin(player_features_df.player_match_id)].copy()
    quarantine["quarantine_reason"] = "match_metadata_not_available"
    quarantine.to_csv(PROCESSED_DIR / "player_features_quarantine.csv", index=False)
    if len(quarantine):
        print(f"  Quarantined {len(quarantine)} player rows without sourced match metadata; none enter training.")
    print(f"  Saved {player_features_path} ({len(player_features_df)} rows, {player_features_df.shape[1]} columns)")
    
    # 5. Compute Match-Level Feature Matrix & Lineup Aggregations
    print("\n5. Computing Match-Level Feature Matrix & Lineup Aggregations...")
    match_features_df = compute_match_features(
        matches_df=matches_df,
        elo_df=elo_df,
        team_features_df=team_features_df,
        player_features_df=player_features_df,
        odds_df=odds_df,
        match_labels_df=match_labels_df
    )
    match_features_path = PROCESSED_DIR / "match_features.csv"
    match_features_df.to_csv(match_features_path, index=False)
    print(f"  Saved {match_features_path} ({len(match_features_df)} rows, {match_features_df.shape[1]} columns)")
    
    # 6. Update SQLite Relational Database with Indexed Tables
    print("\n6. Updating SQLite Database (football_pred.db)...")
    db_path = PROCESSED_DIR / "football_pred.db"
    conn = sqlite3.connect(db_path)
    
    team_features_df.to_sql("team_features", conn, if_exists="replace", index=False)
    player_features_df.to_sql("player_features", conn, if_exists="replace", index=False)
    match_features_df.to_sql("match_features", conn, if_exists="replace", index=False)
    
    # Create indexes for blazing fast querying
    cursor = conn.cursor()
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tf_match_team ON team_features(match_id, team_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_pf_match_player ON player_features(match_id, player_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_mf_match ON match_features(match_id);")
    conn.commit()
    conn.close()
    print(f"  Updated and indexed {db_path}")
    
    elapsed = round(time.time() - start_time, 2)
    print("\n=================================================================")
    print(f"  PHASE 3 FEATURE PIPELINE COMPLETE IN {elapsed} SECONDS!        ")
    print("=================================================================")
    
    return team_features_df, player_features_df, match_features_df

if __name__ == "__main__":
    build_all_features()
