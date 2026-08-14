import os
import requests
import pandas as pd
from pathlib import Path
from src.utils.config import RAW_FOOTBALL_DATA_DIR, FOOTBALL_DATA_SEASONS

def fetch_football_data():
    """
    Downloads historical match results and betting odds CSVs from Football-Data.co.uk
    for the specified Premier League seasons (E0).
    """
    print("=== Fetching Football-Data.co.uk Fixtures and Odds ===")
    
    base_url = "https://www.football-data.co.uk/mmz4281"
    downloaded_files = []
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    for season_name, season_code in FOOTBALL_DATA_SEASONS.items():
        url = f"{base_url}/{season_code}/E0.csv"
        out_path = RAW_FOOTBALL_DATA_DIR / f"E0_{season_code}.csv"
        
        print(f"Downloading {season_name} ({season_code}) from {url}...")
        try:
            res = requests.get(url, headers=headers, timeout=15)
            if res.status_code == 200:
                with open(out_path, "wb") as f:
                    f.write(res.content)
                print(f"  Saved to {out_path}")
                downloaded_files.append(out_path)
            else:
                print(f"  Failed to download {season_name}: Status Code {res.status_code}")
        except Exception as e:
            print(f"  Error downloading {season_name}: {e}")

    return downloaded_files

def parse_and_combine_football_data():
    """
    Combines individual season CSVs into a unified raw fixtures & odds DataFrame.
    """
    dfs = []
    for season_name, season_code in FOOTBALL_DATA_SEASONS.items():
        csv_path = RAW_FOOTBALL_DATA_DIR / f"E0_{season_code}.csv"
        if csv_path.exists():
            try:
                # Try reading with default utf-8, fallback to latin-1
                try:
                    df = pd.read_csv(csv_path)
                except UnicodeDecodeError:
                    df = pd.read_csv(csv_path, encoding="latin-1")
                
                df["Season"] = season_name
                dfs.append(df)
            except Exception as e:
                print(f"Error reading {csv_path}: {e}")

    if dfs:
        combined = pd.concat(dfs, ignore_index=True)
        print(f"Successfully combined Football-Data records: {len(combined)} rows.")
        out_combined = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
        combined.to_csv(out_combined, index=False)
        return combined
    return pd.DataFrame()

if __name__ == "__main__":
    fetch_football_data()
    parse_and_combine_football_data()
