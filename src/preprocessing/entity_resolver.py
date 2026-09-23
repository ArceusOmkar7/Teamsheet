"""
src/preprocessing/entity_resolver.py
======================================
Cross-Source Team and Player Name Resolution.

Raw data from different providers uses inconsistent team names:
  Football-Data.co.uk: "Man United", "Nott'm Forest", "Spurs"
  Understat:           "Manchester United", "Nottingham Forest", "Tottenham"
  FPL API:             team_id=14 (integer code)

This module maps all variants to canonical 3-letter team codes (e.g. ARS, MUN, MCI)
using a deterministic lookup table (TEAM_NAME_MAP) with rapidfuzz fuzzy-match fallback.

Key exports:
  TEAM_NAME_MAP    — dict of all known name variants → 3-letter code
  FULL_TEAM_NAMES  — dict of 3-letter code → full official name
  resolve_team_id(name_or_code) → str  — resolves any input to a 3-letter code
                                          returns "UNKNOWN" if no match found
"""

import json
import pandas as pd
from pathlib import Path
from rapidfuzz import process, fuzz
from src.utils.config import MAPPINGS_DIR

# Canonical Team Mapping Dictionary
TEAM_NAME_MAP = {
    # Arsenal
    "Arsenal": "ARS",
    # Aston Villa
    "Aston Villa": "AVL",
    # Bournemouth
    "Bournemouth": "BOU",
    # Brentford
    "Brentford": "BRE",
    # Brighton & Hove Albion
    "Brighton": "BHA",
    "Brighton & Hove Albion": "BHA",
    # Burnley
    "Burnley": "BUR",
    # Chelsea
    "Chelsea": "CHE",
    # Coventry City
    "Coventry": "COV",
    "Coventry City": "COV",
    # Crystal Palace
    "Crystal Palace": "CRY",
    # Everton
    "Everton": "EVE",
    # Fulham
    "Fulham": "FUL",
    # Hull City
    "Hull": "HUL",
    "Hull City": "HUL",
    # Ipswich Town
    "Ipswich": "IPS",
    "Ipswich Town": "IPS",
    # Leeds United
    "Leeds": "LEE",
    "Leeds United": "LEE",
    # Leicester City
    "Leicester": "LEI",
    "Leicester City": "LEI",
    # Liverpool
    "Liverpool": "LIV",
    # Luton Town
    "Luton": "LUT",
    "Luton Town": "LUT",
    # Manchester City
    "Man City": "MCI",
    "Manchester City": "MCI",
    # Manchester United
    "Man United": "MUN",
    "Manchester United": "MUN",
    "Man Utd": "MUN",
    # Newcastle United
    "Newcastle": "NCA",
    "Newcastle United": "NCA",
    # Norwich City
    "Norwich": "NOR",
    "Norwich City": "NOR",
    # Nottingham Forest
    "Nottingham Forest": "NFO",
    "Nottingham": "NFO",
    "Nott'm Forest": "NFO",
    # Sheffield United
    "Sheffield United": "SHU",
    "Sheffield Utd": "SHU",
    # Southampton
    "Southampton": "SOU",
    # Sunderland
    "Sunderland": "SUN",
    # Tottenham Hotspur
    "Tottenham": "TOT",
    "Spurs": "TOT",
    "Tottenham Hotspur": "TOT",
    # Watford
    "Watford": "WAT",
    # West Bromwich Albion
    "West Brom": "WBA",
    "West Bromwich Albion": "WBA",
    # West Ham United
    "West Ham": "WHU",
    "West Ham United": "WHU",
    # Wolverhampton Wanderers
    "Wolves": "WOL",
    "Wolverhampton Wanderers": "WOL"
}

FULL_TEAM_NAMES = {
    "ARS": "Arsenal",
    "AVL": "Aston Villa",
    "BOU": "Bournemouth",
    "BRE": "Brentford",
    "BHA": "Brighton & Hove Albion",
    "BUR": "Burnley",
    "CHE": "Chelsea",
    "COV": "Coventry City",
    "CRY": "Crystal Palace",
    "EVE": "Everton",
    "FUL": "Fulham",
    "HUL": "Hull City",
    "IPS": "Ipswich Town",
    "LEE": "Leeds United",
    "LEI": "Leicester City",
    "LIV": "Liverpool",
    "LUT": "Luton Town",
    "MCI": "Manchester City",
    "MUN": "Manchester United",
    "NCA": "Newcastle United",
    "NOR": "Norwich City",
    "NFO": "Nottingham Forest",
    "SHU": "Sheffield United",
    "SOU": "Southampton",
    "SUN": "Sunderland",
    "TOT": "Tottenham Hotspur",
    "WAT": "Watford",
    "WBA": "West Bromwich Albion",
    "WHU": "West Ham United",
    "WOL": "Wolverhampton Wanderers"
}

def resolve_team_id(team_name: str) -> str:
    """Returns canonical 3-letter team ID for any given raw team string."""
    if not team_name or not isinstance(team_name, str):
        return "UNKNOWN"
    clean_name = team_name.strip()
    upper = clean_name.upper()
    if upper in FULL_TEAM_NAMES:
        return upper
    if clean_name in TEAM_NAME_MAP:
        return TEAM_NAME_MAP[clean_name]
    
    # Fuzzy fallback matching
    match = process.extractOne(clean_name, TEAM_NAME_MAP.keys(), scorer=fuzz.ratio)
    if match and match[1] >= 80:
        return TEAM_NAME_MAP[match[0]]
        
    return "UNKNOWN"

def build_and_save_mappings():
    """Saves static team mapping JSON files to data/mappings/."""
    team_mapping_path = MAPPINGS_DIR / "team_mapping.json"
    with open(team_mapping_path, "w") as f:
        json.dump({
            "raw_to_code": TEAM_NAME_MAP,
            "code_to_full": FULL_TEAM_NAMES
        }, f, indent=2)
    print(f"Saved team mappings to {team_mapping_path}")

def match_player_names(name_a: str, choices_b: list, score_cutoff=85):
    """
    Fuzzy matches a player name against a list of target names.
    Returns best matching name or None if score < cutoff.
    """
    if not name_a or not choices_b:
        return None
    match = process.extractOne(name_a, choices_b, scorer=fuzz.WRatio)
    if match and match[1] >= score_cutoff:
        return match[0]
    return None

if __name__ == "__main__":
    build_and_save_mappings()
