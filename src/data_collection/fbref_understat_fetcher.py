import os
import json
import time
import requests
import pandas as pd
from pathlib import Path
from bs4 import BeautifulSoup
from src.utils.config import RAW_STATS_DIR, TARGET_LEAGUE, SEASONS

def fetch_understat_data():
    """
    Fetches team and player match logs from Understat using soccerdata or direct JSON extraction.
    Covers Premier League for seasons 2020-2025.
    """
    print("=== Fetching Advanced Stats via Understat ===")
    
    try:
        import soccerdata as sd
        print("Using soccerdata Understat module...")
        understat = sd.Understat(leagues=TARGET_LEAGUE, seasons=SEASONS)
        
        # Match log stats
        print("Fetching match schedule and xG from Understat...")
        match_df = understat.read_schedule()
        match_out = RAW_STATS_DIR / "understat_matches_raw.csv"
        match_df.to_csv(match_out)
        print(f"Saved Understat matches to {match_out}")
        
        # Player season match logs
        print("Fetching player match stats from Understat...")
        player_df = understat.read_player_match_stats()
        player_out = RAW_STATS_DIR / "understat_player_stats_raw.csv"
        player_df.to_csv(player_out)
        print(f"Saved Understat player stats to {player_out}")
        
        return match_df, player_df

    except Exception as e:
        print(f"soccerdata Understat query encountered an issue: {e}")
        print("Fallback to direct Understat web extraction...")
        return fetch_understat_direct()

def fetch_understat_direct():
    """
    Direct fall-back fetcher for Understat Premier League match and player xG data.
    Understat embeds JSON objects in script tags on match/league pages.
    """
    season_years = [2020, 2021, 2022, 2023, 2024]
    base_url = "https://understat.com/league/EPL"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    all_matches = []
    
    for year in season_years:
        url = f"{base_url}/{year}"
        print(f"Fetching Understat page for EPL {year}...")
        try:
            res = requests.get(url, headers=headers, timeout=15)
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, "html.parser")
                scripts = soup.find_all("script")
                
                for s in scripts:
                    if s.string and "datesData" in s.string:
                        # Extract JSON string from javascript
                        json_str = s.string.split("JSON.parse('")[1].split("')")[0]
                        # Decode hex escapes
                        json_str = json_str.encode("utf-8").decode("unicode-escape")
                        matches_data = json.loads(json_str)
                        for m in matches_data:
                            m["season_year"] = year
                            all_matches.append(m)
            time.sleep(1)
        except Exception as err:
            print(f"Error fetching direct Understat for {year}: {err}")
            
    if all_matches:
        df_matches = pd.DataFrame(all_matches)
        match_out = RAW_STATS_DIR / "understat_matches_direct.csv"
        df_matches.to_csv(match_out, index=False)
        print(f"Saved direct Understat matches to {match_out}")
        return df_matches, pd.DataFrame()
    return pd.DataFrame(), pd.DataFrame()

def fetch_fbref_data():
    """
    Fetches FBref team and player match logs via soccerdata.
    """
    print("=== Fetching FBref Team & Player Detailed Stats ===")
    try:
        import soccerdata as sd
        fbref = sd.FBref(leagues=TARGET_LEAGUE, seasons=SEASONS)
        
        print("Fetching FBref match schedule...")
        schedule_df = fbref.read_schedule()
        schedule_out = RAW_STATS_DIR / "fbref_schedule_raw.csv"
        schedule_df.to_csv(schedule_out)
        
        print("Fetching FBref player match logs...")
        player_df = fbref.read_player_match_stats(stat_type="summary")
        player_out = RAW_STATS_DIR / "fbref_player_stats_raw.csv"
        player_df.to_csv(player_out)
        print(f"Saved FBref player stats to {player_out}")
        
        return schedule_df, player_df
    except Exception as e:
        print(f"Notice: FBref extraction via soccerdata returned: {e}")
        return pd.DataFrame(), pd.DataFrame()

if __name__ == "__main__":
    fetch_understat_data()
    fetch_fbref_data()
