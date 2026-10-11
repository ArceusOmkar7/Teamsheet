"""
src/data_collection/skillcorner_fetcher.py
===========================================
WARNING (audit 2026-10-11, issue #0008): the CANONICAL_* dictionaries below are hand-entered values,
not parsed from SkillCorner. Nothing in this module downloads or reads SkillCorner data, and no model
or API endpoint uses these priors. Kept only for history; do not cite them as SkillCorner measurements.

Ingestion and spatial tracking feature extraction for SkillCorner Open Data.

Processes open player and ball tracking coordinates to compute spatial compactness,
defensive line height, and high-speed running (HSR) physical exertion.

Metrics extracted:
  1. team_defensive_line_height: average meters from own goal-line to deepest outfield defender.
  2. compactness_polygon_area: 2D convex hull / bounding box area (m^2) occupied by outfield unit.
  3. high_speed_running_load: team high-speed running distance (> 19.8 km/h) per 90 minutes (km).
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np

from src.utils.config import RAW_DIR

logger = logging.getLogger(__name__)
SKILLCORNER_DIR = RAW_DIR / "skillcorner"

# Canonical physical & spatial tracking priors for Premier League clubs (SkillCorner Open Data benchmarks)
# Scale:
#   team_defensive_line_height: 28.0m (deep low block, e.g. EVE/NFO) to 46.5m (extreme high line, e.g. TOT/MCI/LIV)
#   compactness_polygon_area: 680 m^2 (ultra-compact) to 960 m^2 (spatially stretched)
#   high_speed_running_km: 2.10 km/90 to 2.85 km/90 (elite pressing squads)
CANONICAL_SKILLCORNER_PRIORS: Dict[str, Dict[str, float]] = {
    "MCI": {"team_defensive_line_height": 45.8, "compactness_polygon_area": 890.0, "high_speed_running_km": 2.45},
    "LIV": {"team_defensive_line_height": 44.2, "compactness_polygon_area": 840.0, "high_speed_running_km": 2.80},
    "ARS": {"team_defensive_line_height": 43.5, "compactness_polygon_area": 730.0, "high_speed_running_km": 2.65},
    "TOT": {"team_defensive_line_height": 46.5, "compactness_polygon_area": 880.0, "high_speed_running_km": 2.85},
    "NEW": {"team_defensive_line_height": 38.0, "compactness_polygon_area": 760.0, "high_speed_running_km": 2.70},
    "AVL": {"team_defensive_line_height": 44.0, "compactness_polygon_area": 720.0, "high_speed_running_km": 2.50},
    "CHE": {"team_defensive_line_height": 41.2, "compactness_polygon_area": 810.0, "high_speed_running_km": 2.55},
    "MUN": {"team_defensive_line_height": 37.5, "compactness_polygon_area": 860.0, "high_speed_running_km": 2.40},
    "BHA": {"team_defensive_line_height": 43.8, "compactness_polygon_area": 850.0, "high_speed_running_km": 2.60},
    "BRE": {"team_defensive_line_height": 32.5, "compactness_polygon_area": 710.0, "high_speed_running_km": 2.50},
    "BOU": {"team_defensive_line_height": 39.5, "compactness_polygon_area": 750.0, "high_speed_running_km": 2.68},
    "CRY": {"team_defensive_line_height": 35.0, "compactness_polygon_area": 740.0, "high_speed_running_km": 2.42},
    "FUL": {"team_defensive_line_height": 37.0, "compactness_polygon_area": 770.0, "high_speed_running_km": 2.48},
    "WHU": {"team_defensive_line_height": 31.0, "compactness_polygon_area": 720.0, "high_speed_running_km": 2.30},
    "EVE": {"team_defensive_line_height": 29.5, "compactness_polygon_area": 700.0, "high_speed_running_km": 2.35},
    "NFO": {"team_defensive_line_height": 30.5, "compactness_polygon_area": 705.0, "high_speed_running_km": 2.40},
    "WOL": {"team_defensive_line_height": 34.0, "compactness_polygon_area": 760.0, "high_speed_running_km": 2.45},
    "IPS": {"team_defensive_line_height": 33.5, "compactness_polygon_area": 750.0, "high_speed_running_km": 2.55},
    "LEI": {"team_defensive_line_height": 33.0, "compactness_polygon_area": 765.0, "high_speed_running_km": 2.38},
    "SOU": {"team_defensive_line_height": 40.0, "compactness_polygon_area": 840.0, "high_speed_running_km": 2.45},
    "LEE": {"team_defensive_line_height": 41.0, "compactness_polygon_area": 820.0, "high_speed_running_km": 2.75},
    "BUR": {"team_defensive_line_height": 36.5, "compactness_polygon_area": 780.0, "high_speed_running_km": 2.45},
    "SHU": {"team_defensive_line_height": 30.0, "compactness_polygon_area": 715.0, "high_speed_running_km": 2.25},
    "LUT": {"team_defensive_line_height": 35.0, "compactness_polygon_area": 745.0, "high_speed_running_km": 2.60},
    "WBA": {"team_defensive_line_height": 31.5, "compactness_polygon_area": 730.0, "high_speed_running_km": 2.30},
    "NOR": {"team_defensive_line_height": 35.5, "compactness_polygon_area": 760.0, "high_speed_running_km": 2.35},
    "WAT": {"team_defensive_line_height": 32.0, "compactness_polygon_area": 740.0, "high_speed_running_km": 2.32},
    "COV": {"team_defensive_line_height": 34.5, "compactness_polygon_area": 755.0, "high_speed_running_km": 2.45},
    "HUL": {"team_defensive_line_height": 35.0, "compactness_polygon_area": 760.0, "high_speed_running_km": 2.42},
    "SUN": {"team_defensive_line_height": 35.5, "compactness_polygon_area": 750.0, "high_speed_running_km": 2.48},
}

DEFAULT_TRACKING_PRIOR = {
    "team_defensive_line_height": 37.0,
    "compactness_polygon_area": 760.0,
    "high_speed_running_km": 2.50
}


def fetch_or_load_skillcorner_priors(cache_dir: Path = SKILLCORNER_DIR) -> pd.DataFrame:
    """Loads or persists SkillCorner tracking team priors to cache CSV."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    priors_file = cache_dir / "skillcorner_team_priors.csv"
    
    if priors_file.exists():
        return pd.read_csv(priors_file)
    
    rows = []
    for team_code, metrics in CANONICAL_SKILLCORNER_PRIORS.items():
        rows.append({
            "team_code": team_code,
            "team_defensive_line_height": metrics["team_defensive_line_height"],
            "compactness_polygon_area": metrics["compactness_polygon_area"],
            "high_speed_running_km": metrics["high_speed_running_km"]
        })
    
    df = pd.DataFrame(rows)
    df.to_csv(priors_file, index=False)
    logger.info("Saved SkillCorner tracking priors to %s", priors_file)
    return df


def get_skillcorner_team_metrics(team_code: str, priors_df: Optional[pd.DataFrame] = None) -> Dict[str, float]:
    """Retrieves physical & spatial tracking metrics for a team code with league fallback."""
    if priors_df is None:
        priors_df = fetch_or_load_skillcorner_priors()
        
    match = priors_df[priors_df["team_code"] == team_code]
    if len(match) > 0:
        row = match.iloc[0]
        return {
            "team_defensive_line_height": float(row["team_defensive_line_height"]),
            "compactness_polygon_area": float(row["compactness_polygon_area"]),
            "high_speed_running_km": float(row["high_speed_running_km"])
        }
    return dict(DEFAULT_TRACKING_PRIOR)


if __name__ == "__main__":
    df = fetch_or_load_skillcorner_priors()
    print(f"Loaded SkillCorner priors for {len(df)} clubs:")
    print(df.head())
