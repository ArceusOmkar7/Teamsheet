"""
src/preprocessing/player_crosswalk.py
======================================
Player ID crosswalk (FPL <-> Understat) and dated squad membership.

Inputs:
  data/raw/availability/fpl_players_raw.csv, fpl_teams_raw.csv, fpl_bootstrap_raw.json (current FPL snapshot)
  data/raw/stats/understat_player_match_logs_raw.csv                                (Understat appearances)
  data/raw/reep/reep_player_keys.csv  (trimmed Reep register, CC0: github.com/withqwerty/reep)
Outputs (data/processed/):
  player_crosswalk.csv         fpl_id, fpl_code, understat_id, method, name_score
  player_crosswalk_rejected.csv  candidates that failed the rules below (kept for audit, never linked)
  squad_membership.csv         player_id (UND_*), team_id, from_date, to_date, source

Design decisions:
  - Primary link: FPL `code` == Reep key_opta_numeric -> Reep key_understat (verified 2026-10-11: 471 of 662
    FPL players link to Understat players we hold; the 4 low name-similarity links were nicknames, all correct).
  - Fallback 1: exact normalized full-name match, unique within Understat, same current club as the last
    Understat appearance. Fallback 2: fuzzy name similarity >= FUZZY_ACCEPT AND same club. Everything else
    (e.g. same name at another club, Alfie vs Charlie Cresswell) is written to the rejected file, never linked.
  - Squad spells come from Understat appearances (a spell = consecutive appearances for one club). The
    current FPL snapshot adds an open spell (to_date empty) for linked players, which is what fixes
    players being shown at clubs they left (#0004).

Run: python -m src.preprocessing.player_crosswalk
"""

import io
import json
import re
import unicodedata

import pandas as pd
import requests
from rapidfuzz import fuzz

from src.preprocessing.entity_resolver import resolve_team_id
from src.utils.config import PROCESSED_DIR, RAW_AVAILABILITY_DIR, RAW_DIR, RAW_STATS_DIR

REEP_PEOPLE_URL = "https://raw.githubusercontent.com/withqwerty/reep/main/data/people.csv"
REEP_KEYS_PATH = RAW_DIR / "reep" / "reep_player_keys.csv"
REEP_COLUMNS = ["reep_id", "name", "date_of_birth", "key_opta_numeric", "key_understat"]
REVIEW_THRESHOLD = 85
FUZZY_ACCEPT = 90  # same club + this similarity: verified 2026-10-11 to accept only true matches (Alysson, Yarmoliuk, John Victor)


def download_reep_keys(timeout_s: int = 120) -> pd.DataFrame:
    """Downloads Reep people.csv (~66 MB) and keeps only rows/columns needed for the FPL<->Understat link."""
    res = requests.get(REEP_PEOPLE_URL, timeout=timeout_s)
    res.raise_for_status()
    people = pd.read_csv(io.BytesIO(res.content), usecols=REEP_COLUMNS, dtype=str)
    keys = people.dropna(subset=["key_opta_numeric", "key_understat"])
    REEP_KEYS_PATH.parent.mkdir(parents=True, exist_ok=True)
    keys.to_csv(REEP_KEYS_PATH, index=False)
    return keys


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", "", s).strip()


def _load_fpl() -> pd.DataFrame:
    fpl = pd.read_csv(RAW_AVAILABILITY_DIR / "fpl_players_raw.csv", dtype=str)
    teams = pd.read_csv(RAW_AVAILABILITY_DIR / "fpl_teams_raw.csv", dtype=str)
    team_names = dict(zip(teams["id"], teams["name"]))
    fpl["team_id"] = [resolve_team_id(team_names[t]) for t in fpl["team"]]
    fpl["fpl_id"] = "FPL_" + fpl["id"]
    fpl["full_name"] = fpl["first_name"] + " " + fpl["second_name"]
    return fpl


def _load_understat_appearances() -> pd.DataFrame:
    und = pd.read_csv(
        RAW_STATS_DIR / "understat_player_match_logs_raw.csv",
        usecols=["player_id", "player", "team", "game"], dtype=str,
    )
    und["date"] = und["game"].str[:10]
    und["team_id"] = [resolve_team_id(t) for t in und["team"]]
    und["understat_id"] = "UND_" + und["player_id"]
    return und


def build_crosswalk(fpl: pd.DataFrame, und: pd.DataFrame, reep: pd.DataFrame):
    """Returns (crosswalk, review) DataFrames."""
    last = und.sort_values("date").groupby("player_id").tail(1).set_index("player_id")

    reep = reep.drop_duplicates("key_opta_numeric")
    linked = fpl.merge(reep, left_on="code", right_on="key_opta_numeric", how="inner")
    linked = linked[linked["key_understat"].isin(last.index)]
    xwalk = pd.DataFrame({
        "fpl_id": linked["fpl_id"],
        "fpl_code": linked["code"],
        "understat_id": "UND_" + linked["key_understat"],
        "method": "reep_opta",
        "name_score": [
            round(fuzz.token_set_ratio(_norm(a), _norm(b)), 1)
            for a, b in zip(linked["full_name"], linked["key_understat"].map(last["player"]))
        ],
    })

    # Fallback: exact normalized name, unique in Understat, same club as last Understat appearance.
    taken = set(xwalk["understat_id"])
    rest = fpl[~fpl["fpl_id"].isin(xwalk["fpl_id"])]
    last_by_name = last.assign(n=last["player"].map(_norm)).reset_index()
    name_counts = last_by_name["n"].value_counts()
    by_name = last_by_name[last_by_name["n"].map(name_counts) == 1].set_index("n")

    fallback, review = [], []
    for _, p in rest.iterrows():
        for candidate in (_norm(p["full_name"]), _norm(p["web_name"])):
            if candidate in by_name.index:
                u = by_name.loc[candidate]
                uid = "UND_" + u["player_id"]
                if uid in taken:
                    break
                row = {"fpl_id": p["fpl_id"], "fpl_code": p["code"], "understat_id": uid,
                       "method": "exact_name_same_club", "name_score": 100.0}
                if resolve_team_id(u["team"]) == p["team_id"]:
                    fallback.append(row)
                    taken.add(uid)
                else:
                    review.append({**row, "method": "exact_name_other_club", "understat_name": u["player"],
                                   "understat_last_team": u["team"], "fpl_team": p["team_id"]})
                break
        else:
            scores = last_by_name["n"].map(lambda n: fuzz.token_set_ratio(n, _norm(p["full_name"])))
            best = scores.idxmax()
            if scores[best] >= REVIEW_THRESHOLD:
                u = last_by_name.loc[best]
                uid = "UND_" + u["player_id"]
                row = {"fpl_id": p["fpl_id"], "fpl_code": p["code"], "understat_id": uid,
                       "method": "fuzzy_same_club", "name_score": round(float(scores[best]), 1)}
                same_club = resolve_team_id(u["team"]) == p["team_id"]
                if same_club and scores[best] >= FUZZY_ACCEPT and uid not in taken:
                    fallback.append(row)
                    taken.add(uid)
                else:
                    review.append({**row, "method": "fuzzy", "understat_name": u["player"],
                                   "understat_last_team": u["team"], "fpl_team": p["team_id"]})

    xwalk = pd.concat([xwalk, pd.DataFrame(fallback)], ignore_index=True)
    return xwalk, pd.DataFrame(review)


def build_squad_membership(und: pd.DataFrame, fpl: pd.DataFrame, xwalk: pd.DataFrame, snapshot_date: str) -> pd.DataFrame:
    """Spells of consecutive appearances per (player, club) from Understat, plus open spells from the FPL snapshot."""
    apps = und.sort_values(["understat_id", "date"])[["understat_id", "team_id", "date"]]
    new_spell = (apps["understat_id"] != apps["understat_id"].shift()) | (apps["team_id"] != apps["team_id"].shift())
    apps = apps.assign(spell=new_spell.cumsum())
    spells = apps.groupby("spell").agg(
        player_id=("understat_id", "first"), team_id=("team_id", "first"),
        from_date=("date", "min"), to_date=("date", "max"),
    ).reset_index(drop=True).assign(source="understat_appearances")

    current = fpl.merge(xwalk[["fpl_id", "understat_id"]], on="fpl_id")
    current = current[current["status"] != "u"]  # 'u' = unavailable / left the club in FPL terms
    open_spells = pd.DataFrame({
        "player_id": current["understat_id"], "team_id": current["team_id"],
        "from_date": snapshot_date, "to_date": pd.NA, "source": "fpl_snapshot",
    })
    return pd.concat([spells, open_spells], ignore_index=True)


def _snapshot_date() -> str:
    with open(RAW_AVAILABILITY_DIR / "fpl_bootstrap_raw.json", encoding="utf-8") as f:
        events = json.load(f)["events"]
    current = [e for e in events if e.get("is_current")]
    return current[0]["deadline_time"][:10] if current else ""


def build_all():
    reep = pd.read_csv(REEP_KEYS_PATH, dtype=str) if REEP_KEYS_PATH.exists() else download_reep_keys()
    fpl, und = _load_fpl(), _load_understat_appearances()
    xwalk, review = build_crosswalk(fpl, und, reep)
    squads = build_squad_membership(und, fpl, xwalk, _snapshot_date())
    xwalk.to_csv(PROCESSED_DIR / "player_crosswalk.csv", index=False)
    review.to_csv(PROCESSED_DIR / "player_crosswalk_rejected.csv", index=False)
    squads.to_csv(PROCESSED_DIR / "squad_membership.csv", index=False)
    return xwalk, review, squads


if __name__ == "__main__":
    xw, rv, sq = build_all()
    print(f"crosswalk: {len(xw)} links {xw['method'].value_counts().to_dict()}")
    print(f"rejected candidates: {len(rv)}")
    print(f"squad spells: {len(sq)} ({sq['source'].value_counts().to_dict()})")
