import requests
import pandas as pd
import numpy as np
import time
from pathlib import Path
from src.utils.config import RAW_WEATHER_DIR, RAW_FOOTBALL_DATA_DIR, EPL_STADIUMS

def fetch_weather_fast(delta_only: bool = True):
    """
    Optimized Open-Meteo historical weather fetcher.
    If delta_only is True, only queries Open-Meteo for fixtures missing from matches_weather_raw.csv.
    """
    print("=== Fetching Weather Data via Open-Meteo API ===")
    
    csv_path = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
    if not csv_path.exists():
        print(f"Error: {csv_path} does not exist.")
        return pd.DataFrame()
        
    df = pd.read_csv(csv_path).copy()
    dt_series = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date"]).copy()
    df["Date_dt"] = dt_series
    df = df.dropna(subset=["Date_dt"]).copy()
    df["date_str"] = df["Date_dt"].dt.strftime("%Y-%m-%d")
    
    out_path = RAW_WEATHER_DIR / "matches_weather_raw.csv"
    existing_df = pd.DataFrame()
    existing_keys = set()
    if out_path.exists() and delta_only:
        try:
            existing_df = pd.read_csv(out_path)
            existing_keys = set(zip(existing_df["HomeTeam"].astype(str), existing_df["Date"].astype(str)))
            print(f"  Found {len(existing_df)} cached weather records.")
        except Exception as e:
            print(f"  Notice: Could not load existing weather cache: {e}")

    # Determine missing fixtures with fast list comprehension
    match_keys = list(zip(df["HomeTeam"].astype(str), df["date_str"].astype(str)))
    missing_mask = [k not in existing_keys for k in match_keys]
    missing_df = df[missing_mask].copy()

    if missing_df.empty:
        print("  All matches already have weather records. Zero API requests needed.")
        return existing_df

    print(f"  Fetching weather for {len(missing_df)} missing fixtures...")
    start_date = missing_df["Date_dt"].min().strftime("%Y-%m-%d")
    end_date = missing_df["Date_dt"].max().strftime("%Y-%m-%d")

    missing_home_teams = set(missing_df["HomeTeam"].unique())
    results = []
    
    for home_team in missing_home_teams:
        stadium_info = EPL_STADIUMS.get(home_team)
        if not stadium_info:
            print(f"  Notice: No stadium coordinates found for {home_team}. Skipping weather.")
            continue

        lat, lon, venue = stadium_info["lat"], stadium_info["lon"], stadium_info["venue"]
        print(f"Fetching weather for {home_team} ({venue}) between {start_date} and {end_date}...")
        
        url = "https://archive-api.open-meteo.com/v1/archive"
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": "temperature_2m,precipitation,wind_speed_10m",
            "timezone": "UTC"
        }
        
        for attempt in range(3):
            try:
                res = requests.get(url, params=params, timeout=15)
                if res.status_code == 200:
                    data = res.json()
                    hourly = data.get("hourly", {})
                    times = hourly.get("time", [])
                    temps = hourly.get("temperature_2m", [])
                    precips = hourly.get("precipitation", [])
                    winds = hourly.get("wind_speed_10m", [])
                    
                    # Build hourly lookup dictionary: "YYYY-MM-DD HH:00" -> (temp, precip, wind)
                    lookup = {}
                    for t, temp, prec, w in zip(times, temps, precips, winds):
                        lookup[t] = (temp, prec, w)
                        
                    # Match fixtures for this home team
                    team_fixtures = missing_df[missing_df["HomeTeam"] == home_team]
                    for idx, row in team_fixtures.iterrows():
                        date_str = row["date_str"]
                        time_str = str(row.get("Time", "15:00"))
                        try:
                            hour = int(time_str.split(":")[0])
                        except (ValueError, AttributeError):
                            hour = 15
                            
                        key = f"{date_str}T{hour:02d}:00"
                        weather_vals = lookup.get(key, (np.nan, 0.0, np.nan))
                        
                        results.append({
                            "HomeTeam": home_team,
                            "Date": date_str,
                            "Kickoff_Time": time_str,
                            "Venue": venue,
                            "weather_temp_c": weather_vals[0],
                            "weather_rain": weather_vals[1],
                            "weather_wind_kmh": weather_vals[2]
                        })
                    break
                elif res.status_code == 429:
                    print(f"  Rate limited (429) for {home_team}, retrying in 2 seconds...")
                    time.sleep(2.0)
                else:
                    print(f"  API Error for {home_team}: HTTP {res.status_code}")
                    break
            except Exception as e:
                print(f"  Error fetching weather for {home_team}: {e}")
                break
            
        time.sleep(0.5)

    new_weather_df = pd.DataFrame(results)
    if not existing_df.empty:
        combined_weather = pd.concat([existing_df, new_weather_df], ignore_index=True).drop_duplicates(subset=["HomeTeam", "Date"])
    else:
        combined_weather = new_weather_df

    combined_weather.to_csv(out_path, index=False)
    print(f"Saved weather dataset ({len(combined_weather)} total records, {len(new_weather_df)} newly fetched) to {out_path}")
    return combined_weather

if __name__ == "__main__":
    import numpy as np
    fetch_weather_fast()
