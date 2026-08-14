import requests
import pandas as pd
import json
import time
from pathlib import Path
from src.utils.config import RAW_AVAILABILITY_DIR, RAW_DIR

def fetch_fpl_bootstrap():
    """
    Fetches FPL bootstrap-static dataset containing current players, positions, 
    availability status, injury news, and team details.
    """
    print("=== Fetching Official FPL Bootstrap Data (Players & Availability) ===")
    url = "https://fantasy.premierleague.com/api/bootstrap-static/"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code == 200:
            data = res.json()
            
            # Save raw json dump
            raw_out = RAW_AVAILABILITY_DIR / "fpl_bootstrap_raw.json"
            with open(raw_out, "w") as f:
                json.dump(data, f)
            print(f"Saved FPL bootstrap raw dump to {raw_out}")
            
            # Parse Teams
            teams_df = pd.DataFrame(data.get("teams", []))
            teams_out = RAW_AVAILABILITY_DIR / "fpl_teams_raw.csv"
            teams_df.to_csv(teams_out, index=False)
            print(f"Parsed {len(teams_df)} FPL teams to {teams_out}")
            
            # Parse Players (Elements)
            players_df = pd.DataFrame(data.get("elements", []))
            players_out = RAW_AVAILABILITY_DIR / "fpl_players_raw.csv"
            players_df.to_csv(players_out, index=False)
            print(f"Parsed {len(players_df)} FPL players to {players_out}")
            
            # Extract Availability / Injury Table
            avail_cols = ["id", "web_name", "first_name", "second_name", "team", 
                          "element_type", "status", "chance_of_playing_next_round", 
                          "chance_of_playing_this_round", "news", "news_added"]
            avail_df = players_df[[c for c in avail_cols if c in players_df.columns]].copy()
            avail_out = RAW_AVAILABILITY_DIR / "fpl_availability_raw.csv"
            avail_df.to_csv(avail_out, index=False)
            print(f"Saved availability & injury status records to {avail_out}")
            
            return teams_df, players_df, avail_df
        else:
            print(f"Failed to fetch FPL API: HTTP {res.status_code}")
    except Exception as e:
        print(f"Error fetching FPL bootstrap data: {e}")
        
    return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

def fetch_fpl_player_match_logs(players_df, limit_players=None):
    """
    Fetches per-fixture and per-season historical stats for all players from FPL API.
    Extracts both current season fixture history and multi-season history_past logs.
    """
    print("=== Fetching FPL Per-Player Fixture & Multi-Season History ===")
    if players_df.empty:
        print("No players found in players_df.")
        return pd.DataFrame(), pd.DataFrame()
        
    player_ids = players_df["id"].tolist()
    if limit_players:
        player_ids = player_ids[:limit_players]
        
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    all_history = []
    all_past_history = []
    
    print(f"Fetching history for {len(player_ids)} players...")
    for idx, p_id in enumerate(player_ids):
        url = f"https://fantasy.premierleague.com/api/element-summary/{p_id}/"
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                data = res.json()
                
                # Gameweek / fixture history
                history = data.get("history", [])
                for h in history:
                    h["player_id"] = p_id
                    all_history.append(h)
                    
                # Multi-season historical stats (2020-2025)
                history_past = data.get("history_past", [])
                for hp in history_past:
                    hp["player_id"] = p_id
                    all_past_history.append(hp)
                    
            time.sleep(0.01)
        except Exception as e:
            print(f"Error fetching player history {p_id}: {e}")
            
        if (idx + 1) % 100 == 0:
            print(f"  Processed {idx + 1}/{len(player_ids)} players...")
            
    history_df = pd.DataFrame(all_history)
    out_path = RAW_AVAILABILITY_DIR / "fpl_player_fixture_history_raw.csv"
    history_df.to_csv(out_path, index=False)
    print(f"Saved {len(history_df)} player fixture logs to {out_path}")

    past_df = pd.DataFrame(all_past_history)
    past_out_path = RAW_AVAILABILITY_DIR / "fpl_player_season_history_raw.csv"
    past_df.to_csv(past_out_path, index=False)
    print(f"Saved {len(past_df)} player multi-season history records to {past_out_path}")
    
    return history_df, past_df

if __name__ == "__main__":
    t_df, p_df, a_df = fetch_fpl_bootstrap()
    if not p_df.empty:
        fetch_fpl_player_match_logs(p_df)
