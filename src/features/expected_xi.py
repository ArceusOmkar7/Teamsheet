"""
src/features/expected_xi.py
============================
Pre-match (T-24h) squad pool and position-constrained Expected XI selection.

Inputs:  player_features rows (one per player appearance, rolling stats as of that kickoff) and matches.
Outputs: build_prematch_pool -> one row per (match_id, is_home, candidate player) using only information
         dated strictly before the match; select_expected_xi -> (starters, bench) for one pool.

Design decisions (#0006, #0004):
  - Candidate pool = players whose most recent appearance before the match date was for this club,
    within POOL_WINDOW_DAYS. The old pool was "players who appeared in this match", which leaked who
    was injured or rotated out.
  - Each candidate carries the feature row from their previous appearance, uniformly one match stale
    for every player, so whether a player features in this match cannot leak into the row.
  - Same-day matches never see each other's appearances (state is updated after each date).
  - A transfer is only visible once the player appears for the new club; at inference the FPL
    snapshot gives the current squad instead (src/preprocessing/player_crosswalk.py).
  - XI = exactly 1 GK (if any in pool) + at least MIN_DEFENDERS from CB/FB_WB + best remaining outfield.

Run: imported by src/features/match_features.py and src/models/predict_fixture.py
"""

from typing import List, Tuple

import pandas as pd

POOL_WINDOW_DAYS = 200  # covers the ~100-day summer break; drops players gone from the league
MIN_DEFENDERS = 3
DEFENDER_ROLES = {"CB", "FB_WB"}
DEFAULT_SORT = ["start_rate_last_5", "perf_score_last_5"]


def build_prematch_pool(pf: pd.DataFrame, window_days: int = POOL_WINDOW_DAYS) -> pd.DataFrame:
    """Returns candidate rows for every (match, side) using only appearances strictly before the match date."""
    pf = pf.copy()
    pf["_date"] = pd.to_datetime(pf["date"])
    sides = pf[["match_id", "_date", "team_id", "is_home"]].drop_duplicates(["match_id", "is_home"])

    latest = {}          # player_id -> (team_id, date, row_index)
    members = {}         # team_id -> set of player_ids whose latest appearance was for that team
    out_idx: List[int] = []
    out_keys: List[Tuple[str, int]] = []

    rows_by_date = {d: g for d, g in pf.groupby("_date")}
    for date, day_sides in sides.groupby("_date", sort=True):
        for m_id, team, is_home in day_sides[["match_id", "team_id", "is_home"]].itertuples(index=False):
            for p in sorted(members.get(team, ())):  # sorted: set order is hash-randomized per process (#0009)
                _, last_date, idx = latest[p]
                if (date - last_date).days <= window_days:
                    out_idx.append(idx)
                    out_keys.append((m_id, is_home))
        for idx, p, team in rows_by_date[date][["player_id", "team_id"]].itertuples():
            prev = latest.get(p)
            if prev is not None and prev[0] != team:
                members[prev[0]].discard(p)
            latest[p] = (team, date, idx)
            members.setdefault(team, set()).add(p)

    pool = pf.loc[out_idx].drop(columns="_date").reset_index(drop=True)
    pool["match_id"] = [k[0] for k in out_keys]
    pool["is_home"] = [k[1] for k in out_keys]
    return pool


def select_expected_xi(pool: pd.DataFrame, sort_by: List[str] = DEFAULT_SORT) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Picks 1 GK, at least MIN_DEFENDERS defenders, then the best remaining outfield players up to 11."""
    # player_id is the final tie-break so the XI never depends on row or set order (#0009)
    ranked = pool.sort_values(by=sort_by + ["player_id"], ascending=[False] * len(sort_by) + [True], kind="mergesort")
    gk = ranked[ranked["role_group"] == "GK"].head(1)
    outfield = ranked[ranked["role_group"] != "GK"]
    defenders = outfield[outfield["role_group"].isin(DEFENDER_ROLES)].head(MIN_DEFENDERS)
    rest = outfield.drop(defenders.index).head(11 - len(gk) - len(defenders))
    starters = ranked.loc[ranked.index.isin(pd.concat([gk, defenders, rest]).index)]
    bench = ranked.drop(starters.index)
    return starters, bench
