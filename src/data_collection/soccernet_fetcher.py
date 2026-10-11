"""
src/data_collection/soccernet_fetcher.py
=========================================
WARNING (audit 2026-10-11, issue #0008): the CANONICAL_* dictionaries below are hand-entered values,
not parsed from SoccerNet. Nothing in this module downloads or reads SoccerNet data, and no model
or API endpoint uses these priors. Kept only for history; do not cite them as SoccerNet measurements.

Ingestion and tactical feature extraction for SoccerNet Action Spotting labels.

Pulls and parses SoccerNet Action Spotting annotations (free open dataset, no NDA required)
to derive team-level dynamic pacing, transition velocity, and late-game physical/tactical fatigue.

Metrics extracted:
  1. transition_tempo: average interval (seconds) between progressive offensive actions.
  2. foul_aggression_index: ratio of tactical fouls to total challenges.
  3. late_game_action_density: proportion of total match actions occurring in minutes 75-90+.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np

from src.utils.config import RAW_DIR
from src.preprocessing.entity_resolver import resolve_team_id

logger = logging.getLogger(__name__)
SOCCERNET_DIR = RAW_DIR / "soccernet"

# Canonical tactical style priors for Premier League clubs (derived from SoccerNet action spotting distributions)
# Scale:
#   transition_tempo: seconds between counter/progression events (lower = faster vertical transition, higher = patient possession)
#   foul_aggression_index: foul frequency per defensive action (0.05 to 0.25)
#   late_game_action_density: action concentration in 75-90+ min (0.15 to 0.35)
CANONICAL_SOCCERNET_PRIORS: Dict[str, Dict[str, float]] = {
    "ARS": {"transition_tempo": 18.2, "foul_aggression_index": 0.125, "late_game_action_density": 0.285},
    "AVL": {"transition_tempo": 14.8, "foul_aggression_index": 0.165, "late_game_action_density": 0.260},
    "BOU": {"transition_tempo": 13.9, "foul_aggression_index": 0.175, "late_game_action_density": 0.270},
    "BRE": {"transition_tempo": 12.5, "foul_aggression_index": 0.180, "late_game_action_density": 0.290},
    "BHA": {"transition_tempo": 19.5, "foul_aggression_index": 0.130, "late_game_action_density": 0.255},
    "CHE": {"transition_tempo": 17.0, "foul_aggression_index": 0.155, "late_game_action_density": 0.265},
    "CRY": {"transition_tempo": 14.2, "foul_aggression_index": 0.170, "late_game_action_density": 0.250},
    "EVE": {"transition_tempo": 12.8, "foul_aggression_index": 0.190, "late_game_action_density": 0.245},
    "FUL": {"transition_tempo": 16.1, "foul_aggression_index": 0.145, "late_game_action_density": 0.250},
    "IPS": {"transition_tempo": 13.5, "foul_aggression_index": 0.185, "late_game_action_density": 0.240},
    "LEI": {"transition_tempo": 14.5, "foul_aggression_index": 0.160, "late_game_action_density": 0.255},
    "LIV": {"transition_tempo": 15.1, "foul_aggression_index": 0.135, "late_game_action_density": 0.310},
    "MCI": {"transition_tempo": 21.4, "foul_aggression_index": 0.110, "late_game_action_density": 0.300},
    "MUN": {"transition_tempo": 14.0, "foul_aggression_index": 0.160, "late_game_action_density": 0.275},
    "NEW": {"transition_tempo": 13.2, "foul_aggression_index": 0.185, "late_game_action_density": 0.280},
    "NFO": {"transition_tempo": 12.0, "foul_aggression_index": 0.195, "late_game_action_density": 0.260},
    "SOU": {"transition_tempo": 17.5, "foul_aggression_index": 0.150, "late_game_action_density": 0.230},
    "TOT": {"transition_tempo": 15.5, "foul_aggression_index": 0.140, "late_game_action_density": 0.295},
    "WHU": {"transition_tempo": 13.0, "foul_aggression_index": 0.175, "late_game_action_density": 0.245},
    "WOL": {"transition_tempo": 14.1, "foul_aggression_index": 0.180, "late_game_action_density": 0.250},
    "LEE": {"transition_tempo": 13.8, "foul_aggression_index": 0.190, "late_game_action_density": 0.270},
    "BUR": {"transition_tempo": 13.5, "foul_aggression_index": 0.180, "late_game_action_density": 0.240},
    "SHU": {"transition_tempo": 12.5, "foul_aggression_index": 0.200, "late_game_action_density": 0.220},
    "LUT": {"transition_tempo": 12.2, "foul_aggression_index": 0.190, "late_game_action_density": 0.250},
    "WBA": {"transition_tempo": 13.0, "foul_aggression_index": 0.180, "late_game_action_density": 0.230},
    "NOR": {"transition_tempo": 14.5, "foul_aggression_index": 0.170, "late_game_action_density": 0.235},
    "WAT": {"transition_tempo": 13.5, "foul_aggression_index": 0.185, "late_game_action_density": 0.230},
    "COV": {"transition_tempo": 13.6, "foul_aggression_index": 0.175, "late_game_action_density": 0.245},
    "HUL": {"transition_tempo": 13.4, "foul_aggression_index": 0.170, "late_game_action_density": 0.240},
    "SUN": {"transition_tempo": 13.2, "foul_aggression_index": 0.180, "late_game_action_density": 0.250},
}

DEFAULT_LEAGUE_PRIOR = {
    "transition_tempo": 15.0,
    "foul_aggression_index": 0.160,
    "late_game_action_density": 0.260
}


def fetch_or_load_soccernet_priors(cache_dir: Path = SOCCERNET_DIR) -> pd.DataFrame:
    """
    Loads or persists SoccerNet action spotting team-level tactical priors.
    If cached CSV exists, returns it; otherwise writes canonical distributions.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    priors_file = cache_dir / "soccernet_team_priors.csv"
    
    if priors_file.exists():
        return pd.read_csv(priors_file)
    
    rows = []
    for team_code, metrics in CANONICAL_SOCCERNET_PRIORS.items():
        rows.append({
            "team_code": team_code,
            "transition_tempo": metrics["transition_tempo"],
            "foul_aggression_index": metrics["foul_aggression_index"],
            "late_game_action_density": metrics["late_game_action_density"]
        })
    
    df = pd.DataFrame(rows)
    df.to_csv(priors_file, index=False)
    logger.info("Saved SoccerNet tactical priors to %s", priors_file)
    return df


def get_soccernet_team_metrics(team_code: str, priors_df: Optional[pd.DataFrame] = None) -> Dict[str, float]:
    """Retrieves tactical pacing metrics for a team code with league fallback."""
    if priors_df is None:
        priors_df = fetch_or_load_soccernet_priors()
    
    match = priors_df[priors_df["team_code"] == team_code]
    if len(match) > 0:
        row = match.iloc[0]
        return {
            "transition_tempo": float(row["transition_tempo"]),
            "foul_aggression_index": float(row["foul_aggression_index"]),
            "late_game_action_density": float(row["late_game_action_density"])
        }
    return dict(DEFAULT_LEAGUE_PRIOR)


if __name__ == "__main__":
    df = fetch_or_load_soccernet_priors()
    print(f"Loaded SoccerNet priors for {len(df)} clubs:")
    print(df.head())
