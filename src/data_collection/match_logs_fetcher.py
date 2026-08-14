import pandas as pd
import soccerdata as sd
from pathlib import Path
from src.utils.config import RAW_STATS_DIR, TARGET_LEAGUE, SEASONS

def fetch_understat_player_match_logs():
    """
    Fetches match-by-match granular player performance logs from Understat
    for Premier League across seasons 2020-2025.
    """
    print("=== Fetching Match-by-Match Player Performance Logs via Understat ===")
    
    try:
        understat = sd.Understat(leagues=TARGET_LEAGUE, seasons=SEASONS)
        print("Reading Understat match-by-match player stats...")
        df = understat.read_player_match_stats()
        
        # Reset multi-index if present
        if isinstance(df.index, pd.MultiIndex):
            df = df.reset_index()
            
        out_path = RAW_STATS_DIR / "understat_player_match_logs_raw.csv"
        df.to_csv(out_path, index=False)
        print(f"Saved {len(df)} match-by-match player log records to {out_path}")
        return df
    except Exception as e:
        print(f"Error fetching Understat player match logs: {e}")
        return pd.DataFrame()

if __name__ == "__main__":
    fetch_understat_player_match_logs()
