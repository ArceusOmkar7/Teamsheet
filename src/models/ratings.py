"""
src/models/ratings.py
=====================
Pre-match team ratings beyond the result Elo: pi-ratings and odds-derived Elo.

Inputs:  validated match history (date, season, match_id, home/away team ids and goals) and, for
         odds Elo, de-vigged pre-closing probabilities per match_id.
Outputs: one pre-match covariate per match_id: pi_gd (pi-rating predicted goal difference),
         odds_elo_diff or xg_elo_diff (home minus away rating).

Design decisions:
  - Pi-ratings follow Constantinou & Fenton (2013, JQAS 9(1), section 2) exactly: separate home and
    away ratings, b = 10, c = 3, psi(e) = c log10(1 + e), learning rate lambda for the venue played
    and catch-up gamma for the other venue. Their published lambda = 0.035, gamma = 0.7 were fit on
    EPL 1997/98-2006/07, before every B2 development fold. New teams start at 0 as in the paper.
  - Odds Elo follows Wunderlich & Memmert (2018, PLoS ONE): the rating moves toward the expected
    score implied by that match's de-vigged odds (P(H) + P(D)/2) instead of the result. A match's
    own odds enter only after it is played. Other conventions (day-batched updates, 0.85 season
    shrinkage to 1500, 1420 for clubs absent the previous season) mirror the Phase B result Elo.
  - xG Elo uses the same loop with the target P(H) + P(D)/2 under independent Poisson goals whose
    rates are the match's Understat xG (a "deserved result"); matches without accepted xG skip.
  - Every covariate uses only matches on strictly earlier dates; matches without odds (or xG) do
    not update their Elo (nothing is imputed).

Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import poisson

PI_LAMBDA, PI_GAMMA, PI_B, PI_C = 0.035, 0.7, 10.0, 3.0


def pi_expected(rating: float, b: float = PI_B, c: float = PI_C) -> float:
    """Expected goal difference against the average opponent for one venue rating."""
    return np.sign(rating) * (b ** (abs(rating) / c) - 1)


def pi_update(home: dict, away: dict, goals_home: int, goals_away: int,
              lam: float = PI_LAMBDA, gamma: float = PI_GAMMA, c: float = PI_C):
    """One match update; home/away are {'H': venue rating at home, 'A': rating away}."""
    predicted = pi_expected(home["H"]) - pi_expected(away["A"])
    observed = goals_home - goals_away
    psi = c * np.log10(1 + abs(observed - predicted))
    psi_home = psi if predicted < observed else -psi
    psi_away = psi if predicted > observed else -psi
    new_home_h = home["H"] + psi_home * lam
    new_away_a = away["A"] + psi_away * lam
    return ({"H": new_home_h, "A": home["A"] + (new_home_h - home["H"]) * gamma},
            {"H": away["H"] + (new_away_a - away["A"]) * gamma, "A": new_away_a})


def pi_ratings(matches: pd.DataFrame, lam: float = PI_LAMBDA, gamma: float = PI_GAMMA) -> pd.DataFrame:
    ratings, records = {}, []
    for _, day in matches.sort_values(["date", "match_id"]).groupby("date"):
        for m in day.itertuples():
            h = ratings.setdefault(m.home_team_id, {"H": 0.0, "A": 0.0})
            a = ratings.setdefault(m.away_team_id, {"H": 0.0, "A": 0.0})
            records.append({"match_id": m.match_id, "pi_gd": pi_expected(h["H"]) - pi_expected(a["A"])})
        updates = {}
        for m in day.itertuples():
            new_h, new_a = pi_update(ratings[m.home_team_id], ratings[m.away_team_id],
                                     m.home_goals, m.away_goals, lam, gamma)
            updates[m.home_team_id], updates[m.away_team_id] = new_h, new_a
        ratings.update(updates)
    return pd.DataFrame(records).set_index("match_id")


def odds_elo(matches: pd.DataFrame, probs: pd.DataFrame, k: float = 20, home_advantage: float = 65,
             snapshots: dict = None) -> pd.DataFrame:
    """probs: de-vigged p_home/p_draw/p_away indexed by match_id (pre-closing odds)."""
    target = (probs.p_home + 0.5 * probs.p_draw).to_dict()
    return target_elo(matches, target, k, home_advantage, snapshots).rename(columns={"elo_diff": "odds_elo_diff"})


def xg_expected_score(home_xg: float, away_xg: float, max_goals: int = 15) -> float:
    """P(home win) + P(draw)/2 under independent Poisson goals with the match's xG as rates.
    Uses the score grid so a rate of exactly 0 (certain zero goals) is handled exactly."""
    goals = np.arange(max_goals + 1)
    grid = np.outer(poisson.pmf(goals, home_xg), poisson.pmf(goals, away_xg))
    return float(np.tril(grid, -1).sum() + 0.5 * np.trace(grid))


def xg_elo(matches: pd.DataFrame, k: float = 20, home_advantage: float = 65) -> pd.DataFrame:
    """Elo moved toward each played match's xG-implied expected score; matches without xG skip."""
    played = matches.dropna(subset=["home_xg", "away_xg"])
    target = {m: xg_expected_score(h, a) for m, h, a in zip(played.match_id, played.home_xg, played.away_xg)}
    return target_elo(matches, target, k, home_advantage).rename(columns={"elo_diff": "xg_elo_diff"})


def target_elo(matches: pd.DataFrame, target: dict, k: float, home_advantage: float, snapshots: dict = None) -> pd.DataFrame:
    """Elo whose update target is a per-match expected score (match_id -> value in [0, 1]).
    snapshots, if given, receives date -> current_rating(team) for each match date: the pre-match
    rating any club of that season would have that day (season shrinkage and promotion rules applied)."""
    expected_market = target
    ratings, records = {}, []
    previous_clubs, active_clubs, season = set(), set(), None
    for _, day in matches.sort_values(["date", "match_id"]).groupby("date"):
        for m in day.itertuples():
            if m.season != season:
                previous_clubs, active_clubs = active_clubs, set()
                ratings = {t: 0.85 * r + 0.15 * 1500 for t, r in ratings.items()}
                season = m.season
            for team in [m.home_team_id, m.away_team_id]:
                if team not in active_clubs:
                    if previous_clubs and team not in previous_clubs:
                        ratings[team] = 1420.0
                    ratings.setdefault(team, 1500.0)
                    active_clubs.add(team)
            records.append({"match_id": m.match_id, "elo_diff": ratings[m.home_team_id] - ratings[m.away_team_id]})
        if snapshots is not None:
            frozen, before, active = dict(ratings), set(previous_clubs), set(active_clubs)
            snapshots[day.date.iloc[0]] = lambda team, r=frozen, b=before, a=active: (
                r[team] if team in a else 1420.0 if b and team not in b else r.get(team, 1500.0))
        changes = {}
        for m in day.itertuples():
            if m.match_id not in expected_market or not np.isfinite(expected_market[m.match_id]):
                continue
            h, a = m.home_team_id, m.away_team_id
            expected_elo = expit((ratings[h] + home_advantage - ratings[a]) * np.log(10) / 400)
            delta = k * (expected_market[m.match_id] - expected_elo)
            changes[h] = changes.get(h, 0) + delta
            changes[a] = changes.get(a, 0) - delta
        for team, delta in changes.items():
            ratings[team] += delta
    return pd.DataFrame(records).set_index("match_id")
