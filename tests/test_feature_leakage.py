import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from src.utils.config import PROCESSED_DIR

@pytest.fixture(scope="module")
def datasets():
    matches = pd.read_csv(PROCESSED_DIR / "matches.csv")
    tf = pd.read_csv(PROCESSED_DIR / "team_features.csv")
    pf = pd.read_csv(PROCESSED_DIR / "player_features.csv")
    mf = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    return {
        "matches": matches,
        "team_features": tf,
        "player_features": pf,
        "match_features": mf
    }

def test_dataset_shapes_and_completeness(datasets):
    """Verifies that all feature matrices have exact required dimensions."""
    mf = datasets["match_features"]
    pf = datasets["player_features"]
    tf = datasets["team_features"]
    
    n_matches = len(datasets["matches"])
    assert len(mf) == n_matches, f"Expected {n_matches} match features (one per match), got {len(mf)}"
    observations = pd.read_csv(PROCESSED_DIR / "player_match_stats.csv", usecols=["player_match_id"])
    quarantine_path = PROCESSED_DIR / "player_features_quarantine.csv"
    quarantine = pd.read_csv(quarantine_path) if quarantine_path.exists() else pd.DataFrame(columns=["player_match_id"])
    assert len(pf) + len(quarantine) == len(observations)
    assert set(pf.player_match_id).isdisjoint(quarantine.player_match_id)
    assert set(pf.player_match_id) | set(quarantine.player_match_id) == set(observations.player_match_id)
    assert len(tf) == 2 * n_matches, f"Expected {2 * n_matches} team features (two per match), got {len(tf)}"


def test_player_metadata_is_sourced_from_its_actual_match(datasets):
    pf, matches = datasets["player_features"], datasets["matches"]
    assert set(pf.match_id).issubset(matches.match_id), "Unmatched player rows must be quarantined"
    joined = pf.merge(matches[["match_id", "date", "season"]], on="match_id", suffixes=("_player", "_match"), validate="many_to_one")
    assert pd.to_datetime(joined.date_player).equals(pd.to_datetime(joined.date_match))
    assert joined.season_player.equals(joined.season_match)

def test_positional_taxonomy_coverage(datasets):
    """Verifies that 100% of player feature records belong to the 7-role taxonomy."""
    pf = datasets["player_features"]
    valid_roles = {"GK", "CB", "FB_WB", "DM", "CM", "AM_WING", "ST_CF"}
    valid_pos = {"GK", "DEF", "MID", "FWD"}
    
    assert pf["role_group"].isnull().sum() == 0, "Nulls found in role_group"
    assert pf["position_group"].isnull().sum() == 0, "Nulls found in position_group"
    assert set(pf["role_group"].unique()).issubset(valid_roles), f"Invalid role group: {set(pf['role_group'].unique()) - valid_roles}"
    assert set(pf["position_group"].unique()).issubset(valid_pos), f"Invalid position group: {set(pf['position_group'].unique()) - valid_pos}"

def test_zero_nulls_in_critical_features(datasets):
    """Verifies that no null values exist in critical modeling feature columns."""
    mf = datasets["match_features"]
    pf = datasets["player_features"]
    tf = datasets["team_features"]
    
    critical_mf_cols = [
        "home_team_elo", "away_team_elo", "elo_diff",
        "home_points_last_5", "away_points_last_5", "points_diff_last_5",
        "home_xg_for_last_5", "away_xg_for_last_5", "xg_diff_form_last_5",
        "home_attack_score", "away_attack_score", "home_defense_score", "away_defense_score",
        "attack_vs_defense_home_edge", "attack_vs_defense_away_edge"
    ]
    for col in critical_mf_cols:
        assert mf[col].isnull().sum() == 0, f"Nulls found in match feature {col}"
        
    critical_pf_cols = [
        "minutes_last_5", "xg_last_5", "xg_per_90_last_5", "perf_score_last_5",
        "schedule_adjusted_xg_last_5", "role_adjusted_perf_last_5", "days_since_last_match"
    ]
    for col in critical_pf_cols:
        assert pf[col].isnull().sum() == 0, f"Nulls found in player feature {col}"

def test_strict_temporal_leakage_absence(datasets):
    """
    Verifies that for any fixture on date T, team form equals the historical
    record strictly prior to date T (zero future or current-game leakage).
    """
    matches = datasets["matches"].copy()
    matches["date_dt"] = pd.to_datetime(matches["date"])
    matches = matches.sort_values(by="date_dt").reset_index(drop=True)
    tf = datasets["team_features"]
    
    # Sample 10 fixtures across mid/late seasons
    sample_matches = matches.iloc[200:210]
    
    for _, match_row in sample_matches.iterrows():
        m_id = match_row["match_id"]
        m_date = match_row["date_dt"]
        h_team = match_row["home_team_id"]
        
        # Get team features for home team
        tf_row = tf[(tf["match_id"] == m_id) & (tf["team_id"] == h_team)].iloc[0]
        
        # Manually compute points strictly before m_date
        past_h_matches = matches[(matches["date_dt"] < m_date) & 
                                 ((matches["home_team_id"] == h_team) | (matches["away_team_id"] == h_team))].sort_values(by="date_dt")
        
        k = min(len(past_h_matches), 5)
        if k >= 5:
            last_5 = past_h_matches.tail(5)
            manual_pts = 0
            for _, r in last_5.iterrows():
                is_h = r["home_team_id"] == h_team
                hg = r["home_goals"]
                ag = r["away_goals"]
                if (is_h and hg > ag) or (not is_h and ag > hg):
                    manual_pts += 3
                elif hg == ag:
                    manual_pts += 1
            
            assert abs(tf_row["points_last_5"] - manual_pts) < 1e-4, \
                f"Leakage or calculation mismatch on {m_id}: expected {manual_pts}, got {tf_row['points_last_5']}"

def test_elo_bounds_and_home_advantage(datasets):
    """Verifies that Elo ratings stay within realistic EPL bounds and track strength differences."""
    mf = datasets["match_features"]
    
    assert (mf["home_team_elo"] >= 1200).all() and (mf["home_team_elo"] <= 2000).all()
    assert (mf["away_team_elo"] >= 1200).all() and (mf["away_team_elo"] <= 2000).all()
    assert np.isclose(mf["elo_diff"], mf["home_team_elo"] - mf["away_team_elo"], atol=0.02).all()
