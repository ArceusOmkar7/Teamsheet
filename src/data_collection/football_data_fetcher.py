"""Fetch sourced EPL CSVs and persist HTTP validators tied to their content hashes.

Inputs: Football-Data public season URLs. Outputs: raw CSVs + .http.json metadata.
Decision: failed/invalid downloads raise; a matching local date never proves freshness.
Run: python -m src.data_collection.football_data_fetcher
"""

import os
import hashlib
import json
from datetime import datetime, timezone
from io import BytesIO
import requests
import pandas as pd
from pathlib import Path
from src.utils.config import RAW_FOOTBALL_DATA_DIR, FOOTBALL_DATA_SEASONS


def remote_matches_cache(path, headers):
    """True only for an unchanged HTTP validator AND unchanged cached content."""
    metadata_path = Path(str(path) + ".http.json")
    if not path.exists() or not metadata_path.exists():
        return False
    try:
        meta = json.loads(metadata_path.read_text(encoding="utf-8"))
        if meta["sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
            return False
        pairs = [(meta.get("etag"), headers.get("ETag")),
                 (meta.get("last_modified"), headers.get("Last-Modified"))]
        comparable = [(a, b) for a, b in pairs if a is not None or b is not None]
        return bool(comparable) and all(a is not None and a == b for a, b in comparable)
    except (OSError, ValueError, KeyError):
        return False

def fetch_football_data(force_all: bool = False, target_seasons: list = None):
    """
    Downloads historical match results and betting odds CSVs from Football-Data.co.uk
    for the specified Premier League seasons (E0).
    Skips downloading historical files that already exist on disk unless forced.
    """
    print("=== Fetching Football-Data.co.uk Fixtures and Odds ===")
    
    base_url = "https://football-data.co.uk/mmz4281"
    downloaded_files = []
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    seasons_to_check = FOOTBALL_DATA_SEASONS
    if target_seasons:
        seasons_to_check = {k: v for k, v in FOOTBALL_DATA_SEASONS.items() if k in target_seasons or v in target_seasons}

    # Active season is the latest season
    latest_season_code = list(FOOTBALL_DATA_SEASONS.values())[-1]

    for season_name, season_code in seasons_to_check.items():
        out_path = RAW_FOOTBALL_DATA_DIR / f"E0_{season_code}.csv"
        
        # Skip if already downloaded and not the active season and not force
        if out_path.exists() and season_code != latest_season_code and not force_all:
            print(f"  Cached: {season_name} ({season_code}) already exists locally at {out_path.name}")
            downloaded_files.append(out_path)
            continue

        url = f"{base_url}/{season_code}/E0.csv"
        print(f"Downloading {season_name} ({season_code}) from {url}...")
        res = requests.get(url, headers=headers, timeout=30)
        res.raise_for_status()
        parsed = pd.read_csv(BytesIO(res.content), encoding="utf-8-sig")
        required = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}
        if not required.issubset(parsed.columns) or parsed.dropna(subset=["Date"]).empty:
            raise ValueError(f"Invalid Football-Data season response for {season_name}")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = out_path.with_suffix(".csv.tmp")
        temporary.write_bytes(res.content)
        temporary.replace(out_path)
        metadata = {"url": url, "sha256": hashlib.sha256(res.content).hexdigest(),
                    "etag": res.headers.get("ETag"), "last_modified": res.headers.get("Last-Modified"),
                    "retrieved_at_utc": datetime.now(timezone.utc).isoformat()}
        Path(str(out_path) + ".http.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        print(f"  Saved to {out_path} ({len(res.content)} bytes)")
        downloaded_files.append(out_path)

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
                
                # Filter out empty trailing rows
                df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="any").copy()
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
