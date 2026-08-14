import requests
import pandas as pd
import numpy as np
import time
from pathlib import Path
from src.utils.config import RAW_WEATHER_DIR, RAW_FOOTBALL_DATA_DIR, EPL_STADIUMS

def fetch_weather_fast():
    """
    Optimized Open-Meteo historical weather fetcher.
    Queries 1 request per stadium for the full 2020-2025 date range.
    """
    print("=== Fetching Weather Data via Open-Meteo API (Optimized Bulk) ===")
    
    csv_path = RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv"
    if not csv_path.exists():
        print(f"Error: {csv_path} does not exist.")
        return pd.DataFrame()
        
    df = pd.read_csv(csv_path)
    df["Date_dt"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date_dt"])
    
    # 20 unique stadiums
    results = []
    
    for home_team, stadium_info in EPL_STADIUMS.items():
        lat, lon, venue = stadium_info["lat"], stadium_info["lon"], stadium_info["venue"]
        print(f"Fetching 5-year weather for {home_team} ({venue})...")
        
        url = "https://archive-api.open-meteo.com/v1/archive"
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": "2020-08-01",
            "end_date": "2025-06-01",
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
                    team_fixtures = df[df["HomeTeam"] == home_team]
                    for idx, row in team_fixtures.iterrows():
                        date_str = row["Date_dt"].strftime("%Y-%m-%d")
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
                    print(f"  Rate limited (429) for {home_team}, retrying in 2 seconds (attempt {attempt+1}/3)...")
                    time.sleep(2.0)
                else:
                    print(f"  API Error for {home_team}: HTTP {res.status_code}")
                    break
            except Exception as e:
                print(f"  Error fetching weather for {home_team}: {e}")
                break
            
        time.sleep(1.0)

    weather_df = pd.DataFrame(results)
    out_path = RAW_WEATHER_DIR / "matches_weather_raw.csv"
    weather_df.to_csv(out_path, index=False)
    print(f"Saved optimized weather data ({len(weather_df)} records) to {out_path}")
    return weather_df

if __name__ == "__main__":
    import numpy as np
    fetch_weather_fast()
