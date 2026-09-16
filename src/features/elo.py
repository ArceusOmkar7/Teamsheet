"""
src/features/elo.py
====================
Dynamic Pre-Match Elo Rating System.

Computes a rolling Elo rating for every EPL team updated sequentially after
each match, ensuring all ratings used as model features are strictly prior
to the fixture being predicted (zero future leakage).

Algorithm:
  E_home = 1 / (1 + 10^(-(Elo_home + HFA - Elo_away) / 400))
  ΔElo   = K × MOV_multiplier × (S_actual − E_expected)

Key hyperparameters:
  base_elo        = 1500  (established team initial rating)
  promoted_elo    = 1420  (promoted club initial rating, ~1 div below avg)
  k_factor        = 20    (standard update weight per match)
  home_advantage  = 65    (Elo points equivalent of home field advantage)
  mean_reversion  = 0.15  (season-to-season regression toward 1500, 15%)

Margin-of-Victory (MOV) multiplier:
  1-goal win → ×1.0  |  2-goal win → ×1.5  |  3+ goal win → ×1.75+

Output columns: match_id, home_team_elo, away_team_elo, elo_diff
"""

import pandas as pd
import numpy as np

def compute_pre_match_elo(
    matches_df: pd.DataFrame,
    base_elo: float = 1500.0,
    promoted_elo: float = 1420.0,
    k_factor: float = 20.0,
    home_advantage: float = 65.0,
    mean_reversion: float = 0.15
) -> pd.DataFrame:
    """
    Computes dynamic, leak-free pre-match Elo ratings for every fixture.
    
    Parameters:
        matches_df: DataFrame containing match_id, season, date, home_team_id, away_team_id, home_goals, away_goals.
        base_elo: Initial rating for established teams (1500).
        promoted_elo: Initial rating for promoted clubs (1420).
        k_factor: Standard match weight factor (20).
        home_advantage: Elo points added to home team during expectation calculation (65).
        mean_reversion: Season-to-season regression towards the mean (15%).
        
    Returns:
        DataFrame with match_id, home_team_elo, away_team_elo, elo_diff (home - away).
    """
    df = matches_df.copy()
    df["date_dt"] = pd.to_datetime(df["date"])
    df = df.sort_values(by=["date_dt", "match_id"]).reset_index(drop=True)
    
    # Track teams active per season to identify newly promoted teams
    seasons = df["season"].unique()
    season_teams = {s: set(df[df["season"] == s]["home_team_id"]).union(set(df[df["season"] == s]["away_team_id"])) for s in seasons}
    
    current_elos = {}
    current_season = None
    
    records = []
    
    for idx, row in df.iterrows():
        match_id = row["match_id"]
        season = row["season"]
        h_team = row["home_team_id"]
        a_team = row["away_team_id"]
        h_goals = row.get("home_goals", np.nan)
        a_goals = row.get("away_goals", np.nan)
        
        # Handle season boundary & regression to mean
        if season != current_season:
            if current_season is not None:
                # Regress existing teams toward mean
                for t in current_elos:
                    current_elos[t] = (1.0 - mean_reversion) * current_elos[t] + mean_reversion * base_elo
                
                # Check for promoted teams entering this season
                prev_teams = season_teams.get(current_season, set())
                new_teams = season_teams.get(season, set()) - prev_teams
                for t in new_teams:
                    current_elos[t] = promoted_elo
            else:
                # First season initialization
                for t in season_teams.get(season, set()):
                    current_elos[t] = base_elo
                    
            current_season = season
            
        # Ensure teams are in dictionary
        if h_team not in current_elos:
            current_elos[h_team] = promoted_elo if current_season != seasons[0] else base_elo
        if a_team not in current_elos:
            current_elos[a_team] = promoted_elo if current_season != seasons[0] else base_elo
            
        # Pre-match Elo ratings (Strictly before match result is known)
        h_elo = current_elos[h_team]
        a_elo = current_elos[a_team]
        elo_diff = round(h_elo - a_elo, 2)
        
        records.append({
            "match_id": match_id,
            "home_team_id": h_team,
            "away_team_id": a_team,
            "home_team_elo": round(h_elo, 2),
            "away_team_elo": round(a_elo, 2),
            "elo_diff": elo_diff
        })
        
        # Post-match Elo update if result exists
        if pd.notnull(h_goals) and pd.notnull(a_goals):
            h_g = float(h_goals)
            a_g = float(a_goals)
            
            # Expected outcomes with home advantage
            dr = (h_elo + home_advantage) - a_elo
            e_home = 1.0 / (1.0 + 10.0 ** (-dr / 400.0))
            e_away = 1.0 - e_home
            
            # Actual match outcomes
            if h_g > a_g:
                s_home, s_away = 1.0, 0.0
            elif h_g == a_g:
                s_home, s_away = 0.5, 0.5
            else:
                s_home, s_away = 0.0, 1.0
                
            # Goal margin factor
            goal_margin = abs(h_g - a_g)
            margin_multiplier = 1.0
            if goal_margin == 2:
                margin_multiplier = 1.5
            elif goal_margin >= 3:
                margin_multiplier = 1.75 + (goal_margin - 3) / 8.0
                
            # Update ratings
            delta_h = k_factor * margin_multiplier * (s_home - e_home)
            delta_a = k_factor * margin_multiplier * (s_away - e_away)
            
            current_elos[h_team] = h_elo + delta_h
            current_elos[a_team] = a_elo + delta_a
            
    elo_df = pd.DataFrame(records)
    return elo_df
