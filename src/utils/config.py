import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Data directories
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
MAPPINGS_DIR = DATA_DIR / "mappings"
MODELS_DIR = BASE_DIR / "models"
DB_PATH = PROCESSED_DIR / "football_pred.db"

# Raw subdirectories
RAW_FOOTBALL_DATA_DIR = RAW_DIR / "football_data"
RAW_STATS_DIR = RAW_DIR / "stats"
RAW_AVAILABILITY_DIR = RAW_DIR / "availability"
RAW_WEATHER_DIR = RAW_DIR / "weather"

# Create directories if they do not exist
for path in [
    RAW_DIR,
    PROCESSED_DIR,
    MAPPINGS_DIR,
    MODELS_DIR,
    RAW_FOOTBALL_DATA_DIR,
    RAW_STATS_DIR,
    RAW_AVAILABILITY_DIR,
    RAW_WEATHER_DIR,
]:
    path.mkdir(parents=True, exist_ok=True)

# Target League & Seasons
TARGET_LEAGUE = "ENG-Premier League"
SEASONS = ["2020-2021", "2021-2022", "2022-2023", "2023-2024", "2024-2025"]

# Football-Data.co.uk Season codes for E0 (Premier League)
FOOTBALL_DATA_SEASONS = {
    "2020-2021": "2021",
    "2021-2022": "2122",
    "2022-2023": "2223",
    "2023-2024": "2324",
    "2024-2025": "2425",
}

# Premier League Stadium Coordinates for Weather API
EPL_STADIUMS = {
    "Arsenal": {"lat": 51.5549, "lon": -0.1084, "venue": "Emirates Stadium"},
    "Aston Villa": {"lat": 52.5091, "lon": -1.8847, "venue": "Villa Park"},
    "Bournemouth": {"lat": 50.7352, "lon": -1.8383, "venue": "Vitality Stadium"},
    "Brentford": {"lat": 51.4908, "lon": -0.2887, "venue": "Gtech Community Stadium"},
    "Brighton": {"lat": 50.8618, "lon": -0.0837, "venue": "Amex Stadium"},
    "Burnley": {"lat": 53.7888, "lon": -2.2302, "venue": "Turf Moor"},
    "Chelsea": {"lat": 51.4817, "lon": -0.1910, "venue": "Stamford Bridge"},
    "Crystal Palace": {"lat": 51.3983, "lon": -0.0855, "venue": "Selhurst Park"},
    "Everton": {"lat": 53.4388, "lon": -2.9664, "venue": "Goodison Park"},
    "Fulham": {"lat": 51.4749, "lon": -0.2217, "venue": "Craven Cottage"},
    "Ipswich": {"lat": 52.0547, "lon": 1.1448, "venue": "Portman Road"},
    "Leeds": {"lat": 53.7778, "lon": -1.5722, "venue": "Elland Road"},
    "Leicester": {"lat": 52.6203, "lon": -1.1422, "venue": "King Power Stadium"},
    "Liverpool": {"lat": 53.4308, "lon": -2.9608, "venue": "Anfield"},
    "Luton": {"lat": 51.8841, "lon": -0.4317, "venue": "Kenilworth Road"},
    "Man City": {"lat": 53.4831, "lon": -2.2004, "venue": "Etihad Stadium"},
    "Man United": {"lat": 53.4631, "lon": -2.2913, "venue": "Old Trafford"},
    "Newcastle": {"lat": 54.9756, "lon": -1.6217, "venue": "St. James' Park"},
    "Norwich": {"lat": 52.6221, "lon": 1.3091, "venue": "Carrow Road"},
    "Nottingham Forest": {"lat": 52.9400, "lon": -1.1328, "venue": "City Ground"},
    "Nott'm Forest": {"lat": 52.9400, "lon": -1.1328, "venue": "City Ground"},
    "Sheffield United": {"lat": 53.3703, "lon": -1.4708, "venue": "Bramall Lane"},
    "Southampton": {"lat": 50.9058, "lon": -1.3911, "venue": "St Mary's Stadium"},
    "Tottenham": {"lat": 51.6043, "lon": -0.0664, "venue": "Tottenham Hotspur Stadium"},
    "Watford": {"lat": 51.6498, "lon": -0.4015, "venue": "Vicarage Road"},
    "West Brom": {"lat": 52.5091, "lon": -1.9639, "venue": "The Hawthorns"},
    "West Bromwich Albion": {"lat": 52.5091, "lon": -1.9639, "venue": "The Hawthorns"},
    "West Ham": {"lat": 51.5387, "lon": -0.0166, "venue": "London Stadium"},
    "Wolves": {"lat": 52.5902, "lon": -2.1304, "venue": "Molineux Stadium"},
}
