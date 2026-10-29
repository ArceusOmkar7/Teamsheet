"""
src/data_collection/fotmob_tables.py
====================================
Parses the FotMob page cache (written by fotmob_fetcher) into flat tables and crosswalks. No network.

Inputs:  data/raw/fotmob/matches/*.json.gz, players/*.json.gz, fotmob_matches.csv; Football-Data E0
         season files; data/processed/matches.csv and player_crosswalk.csv.
Outputs (data/raw/fotmob/):
  fotmob_lineups.csv            match_id, team_id, side, person_id, name, role (starter|sub|coach), position ids,
                                shirt, formation, rating, sub_in/sub_out minute, market_value, age, layout_x/y
                                (FotMob's horizontal pitch layout, 0-1, own goal at x=0)
  fotmob_events.csv             goals and cards: match_id, minute, added, type, card, side, person_id, name,
                                own_goal, score after the event
  fotmob_player_match_stats.csv match_id, team_id, person_id, opta_id, name, is_goalkeeper + one column per stat
                                key (fractions add <key>_total)
  fotmob_shots.csv              one row per shot with minute, location (105 x 68 m, attacking x=105), xG, xGOT,
                                outcome, situation, goal-mouth crossing point
  fotmob_team_match_stats.csv   match_id, period, key, title, home, away (values as FotMob shows them)
  fotmob_people.csv             person_id, name, is_coach, birth_date, height_cm, preferred foot, country, position
  fotmob_market_values.csv      person_id, date, value, lower/upper bound, currency, team_id, source
  fotmob_career.csv             person_id, kind (senior|youth|national team|coach), team_id, team, start/end,
                                appearances, goals
  fotmob_match_crosswalk.csv    fotmob_match_id, date, fd_home_team, fd_away_team, match_id (ours, 2020/21+)
  fotmob_player_crosswalk.csv   person_id, opta_id, fpl_id, understat_id
  fotmob_teams.csv              team_id, name (latest FotMob name), team_code (ours, via Football-Data names)

Design decisions:
  - Match-page 'unavailable' lists are never parsed: historically they were updated after kickoff or
    replaced by later lists (docs/fotmob_source_assessment.md), so they are not pre-match data.
  - Player pages describe the player as of the fetch date. Career and market-value rows are dated and
    usable as of their dates; undated profile fields (contract end, current club, current value) are not
    written.
  - Teams are joined to Football-Data and our matches by FotMob team id (names change across seasons):
    each Football-Data / processed team name maps to the FotMob home team it co-occurs with most on the
    same date. An unmapped name or a duplicate key raises.
  - Players link to FPL through optaId == FPL 'code' (verified 40/40 on 29 Oct 2026), then to Understat
    through the existing player_crosswalk.csv.

Run: python -m src.data_collection.fotmob_tables
"""

import gzip
import json
import logging
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

import pandas as pd

from src.data_collection.fotmob_fetcher import RAW_FOTMOB_DIR
from src.utils.config import BASE_DIR, PROCESSED_DIR, RAW_FOOTBALL_DATA_DIR

logger = logging.getLogger(__name__)

E0_DIRS = [BASE_DIR / "data/phase_b/raw", RAW_FOOTBALL_DATA_DIR]
SHOT_FIELDS = ["id", "teamId", "playerId", "min", "minAdded", "period", "x", "y", "expectedGoals",
               "expectedGoalsOnTarget", "eventType", "shotType", "situation", "isOnTarget", "isBlocked",
               "isOwnGoal", "isFromInsideBox", "isSavedOffLine", "keeperId", "playerName", "goalCrossedY",
               "goalCrossedZ"]


def _load(path: Path) -> Dict:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _date(value) -> Optional[str]:
    """ISO date from an ISO string or epoch milliseconds (~1% of FotMob career dates use the latter)."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc).date().isoformat()
    return value[:10]


def parse_lineups(match_id: int, props: Dict) -> List[Dict]:
    lineup = (props.get("content") or {}).get("lineup") or {}
    rows = []
    for side, key in (("home", "homeTeam"), ("away", "awayTeam")):
        team = lineup.get(key) or {}
        base = {"match_id": match_id, "team_id": team.get("id"), "side": side, "formation": team.get("formation")}
        coach = team.get("coach") or {}
        if coach.get("id") or coach.get("name"):  # 463 coaches in 2010/11-2013/14 have a name but no id
            rows.append({**base, "person_id": coach.get("id"), "name": coach.get("name"), "role": "coach"})
        for role, group in (("starter", "starters"), ("sub", "subs")):
            for p in team.get(group) or []:
                perf = p.get("performance") or {}
                events = {e.get("type"): e.get("time") for e in perf.get("substitutionEvents") or []}
                rows.append({**base, "person_id": p.get("id"), "name": p.get("name"), "role": role,
                             "position_id": p.get("positionId"), "usual_position_id": p.get("usualPlayingPositionId"),
                             "shirt": p.get("shirtNumber"), "rating": perf.get("rating"),
                             "sub_in_minute": events.get("subIn"), "sub_out_minute": events.get("subOut"),
                             "market_value": p.get("marketValue"), "age": p.get("age"),
                             "layout_x": (p.get("horizontalLayout") or {}).get("x"),
                             "layout_y": (p.get("horizontalLayout") or {}).get("y")})
    return rows


def parse_player_stats(match_id: int, props: Dict) -> List[Dict]:
    rows = []
    for p in ((props.get("content") or {}).get("playerStats") or {}).values():
        row = {"match_id": match_id, "team_id": p.get("teamId"), "person_id": p.get("id"),
               "opta_id": p.get("optaId"), "name": p.get("name"), "is_goalkeeper": p.get("isGoalkeeper")}
        for group in p.get("stats") or []:
            for item in (group.get("stats") or {}).values():
                key, stat = item.get("key"), item.get("stat") or {}
                if not key or stat.get("type") == "boolean":
                    continue
                row[key] = stat.get("value")
                if "total" in stat:
                    row[f"{key}_total"] = stat["total"]
        rows.append(row)
    return rows


def parse_events(match_id: int, props: Dict) -> List[Dict]:
    """Goals and cards (substitutions are in the line-ups)."""
    events = (((props.get("content") or {}).get("matchFacts") or {}).get("events") or {}).get("events") or []
    rows = []
    for e in events:
        if e.get("type") not in ("Goal", "Card") or e.get("isPenaltyShootoutEvent"):
            continue
        player = e.get("player") or {}
        rows.append({"match_id": match_id, "minute": e.get("time"), "added": e.get("overloadTime"),
                     "type": e["type"].lower(), "card": e.get("card"), "side": "home" if e.get("isHome") else "away",
                     "person_id": player.get("id") or e.get("playerId"), "name": player.get("name") or e.get("nameStr"),
                     "own_goal": bool(e.get("ownGoal")), "home_score": e.get("homeScore"),
                     "away_score": e.get("awayScore")})
    return rows


def parse_shots(match_id: int, props: Dict) -> List[Dict]:
    shots = ((props.get("content") or {}).get("shotmap") or {}).get("shots") or []
    return [{"match_id": match_id, **{f: s.get(f) for f in SHOT_FIELDS}} for s in shots]


def parse_team_stats(match_id: int, props: Dict) -> List[Dict]:
    periods = (((props.get("content") or {}).get("stats") or {}).get("Periods")) or {}
    rows = []
    for period, data in periods.items():
        for group in data.get("stats") or []:
            for item in group.get("stats") or []:
                values = item.get("stats") or [None, None]
                if item.get("type") == "title" or values[0] is None:
                    continue
                rows.append({"match_id": match_id, "period": period, "group": group.get("key"),
                             "key": item.get("key"), "title": item.get("title"), "home": values[0], "away": values[1]})
    return rows


def parse_person(props: Dict) -> Tuple[Dict, List[Dict], List[Dict]]:
    d = props["data"]
    info = {x.get("title"): (x.get("value") or {}) for x in d.get("playerInformation") or []}
    person = {"person_id": d["id"], "name": d.get("name"), "is_coach": d.get("isCoach"),
              "birth_date": _date((d.get("birthDate") or {}).get("utcTime")),
              "height_cm": info.get("Height", {}).get("numberValue"),
              "preferred_foot": info.get("Preferred foot", {}).get("fallback"),
              "country": info.get("Country", {}).get("fallback"),
              "primary_position": ((d.get("positionDescription") or {}).get("primaryPosition") or {}).get("key")}
    values = [{"person_id": d["id"], "date": _date(v.get("date")), "value": v.get("value"),
               "lower_bound": v.get("lowerBound"), "upper_bound": v.get("upperBound"), "currency": v.get("currency"),
               "team_id": v.get("teamId"), "source": v.get("source")}
              for v in (d.get("marketValues") or {}).get("values") or []]
    career = []
    for kind, item in (((d.get("careerHistory") or {}).get("careerItems")) or {}).items():
        for e in item.get("teamEntries") or []:
            career.append({"person_id": d["id"], "kind": kind, "team_id": e.get("teamId"), "team": e.get("team"),
                           "start_date": _date(e.get("startDate")), "end_date": _date(e.get("endDate")),
                           "appearances": e.get("appearances"), "goals": e.get("goals")})
    return person, values, career


def _team_name_map(names_by_date: pd.DataFrame, fotmob: pd.DataFrame, name_col: str) -> Dict[str, int]:
    """Maps each team name to the FotMob home team id it co-occurs with most on the same date."""
    home_by_date = fotmob.groupby("date").home_team_id.apply(list).to_dict()
    pairs = Counter((r[name_col], team_id) for r in names_by_date.to_dict("records")
                    for team_id in home_by_date.get(r["date"], []))
    mapping: Dict[str, int] = {}
    for (name, team_id), _ in pairs.most_common():
        mapping.setdefault(name, team_id)
    missing = set(names_by_date[name_col]) - set(mapping)
    if missing:
        raise ValueError(f"team names without a FotMob id: {sorted(missing)}")
    return mapping


def build_match_crosswalk(fotmob: pd.DataFrame, football_data: pd.DataFrame, ours: pd.DataFrame) -> pd.DataFrame:
    fotmob = fotmob.assign(date=pd.to_datetime(fotmob.kickoff_utc).dt.strftime("%Y-%m-%d"))
    football_data = football_data[football_data.date >= fotmob.date.min()]  # E0 files start in 2005/06
    fd_map = _team_name_map(football_data, fotmob, "HomeTeam")
    fd = football_data.assign(home_team_id=football_data.HomeTeam.map(fd_map),
                              away_team_id=football_data.AwayTeam.map(fd_map))
    our_map = _team_name_map(ours, fotmob, "home_team_id")
    ours = ours.assign(fm_home=ours.home_team_id.map(our_map), fm_away=ours.away_team_id.map(our_map))
    keys = ["date", "home_team_id", "away_team_id"]
    out = fotmob[["match_id"] + keys].rename(columns={"match_id": "fotmob_match_id"})
    out = out.merge(fd[keys + ["HomeTeam", "AwayTeam"]].rename(
        columns={"HomeTeam": "fd_home_team", "AwayTeam": "fd_away_team"}), on=keys, how="left", validate="1:1")
    out = out.merge(ours[["date", "fm_home", "fm_away", "match_id"]].rename(
        columns={"fm_home": "home_team_id", "fm_away": "away_team_id"}), on=keys, how="left", validate="1:1")
    return out


def build_player_crosswalk(stats: pd.DataFrame, fpl_crosswalk: pd.DataFrame) -> pd.DataFrame:
    people = stats.loc[stats.person_id != 0, ["person_id", "opta_id"]].dropna()  # id 0: FotMob's unknown player
    people = people.assign(opta_id=people.opta_id.astype(int)).drop_duplicates()
    ambiguous = people.person_id[people.person_id.duplicated()].unique()
    if len(ambiguous):
        logger.warning("FotMob people with more than one optaId left unlinked: %s", sorted(ambiguous))
        people = people[~people.person_id.isin(ambiguous)]
    if people.opta_id.duplicated().any():  # duplicate FotMob profiles of one player (e.g. Alex Matos)
        logger.warning("optaIds shared by several FotMob ids: %s",
                       sorted(people.opta_id[people.opta_id.duplicated()]))
    fpl = fpl_crosswalk[["fpl_id", "fpl_code", "understat_id"]].drop_duplicates("fpl_code")
    return people.merge(fpl, left_on="opta_id", right_on="fpl_code", how="left").drop(columns="fpl_code")


def build_teams(fotmob: pd.DataFrame, match_crosswalk: pd.DataFrame) -> pd.DataFrame:
    """FotMob team id -> latest FotMob name and our team code (resolved from the joined Football-Data name)."""
    from src.data_collection.historical_backfill import team_id as fd_team_code
    latest = (pd.concat([fotmob[["kickoff_utc", "home_team_id", "home_team"]].set_axis(["t", "team_id", "name"], axis=1),
                         fotmob[["kickoff_utc", "away_team_id", "away_team"]].set_axis(["t", "team_id", "name"], axis=1)])
              .sort_values("t").drop_duplicates("team_id", keep="last")[["team_id", "name"]])
    fd = pd.concat([match_crosswalk[["home_team_id", "fd_home_team"]].set_axis(["team_id", "fd"], axis=1),
                    match_crosswalk[["away_team_id", "fd_away_team"]].set_axis(["team_id", "fd"], axis=1)]).dropna()
    codes = fd.drop_duplicates().assign(team_code=lambda d: d.fd.map(fd_team_code))
    if codes.team_id.duplicated().any():
        raise ValueError(f"FotMob team ids with several codes: {sorted(codes.team_id[codes.team_id.duplicated()])}")
    return latest.merge(codes[["team_id", "team_code"]], on="team_id", how="left").sort_values("name")


def _matches(out_dir: Path) -> Iterator[Tuple[int, Dict]]:
    for match_id in pd.read_csv(out_dir / "fotmob_matches.csv").match_id:
        yield int(match_id), _load(out_dir / "matches" / f"{match_id}.json.gz")


def _football_data() -> pd.DataFrame:
    files = {}
    for folder in E0_DIRS:
        files.update({p.name: p for p in folder.glob("E0_*.csv")})
    frames = [pd.read_csv(p, usecols=["Date", "HomeTeam", "AwayTeam"], encoding="latin-1") for p in files.values()]
    fd = pd.concat(frames, ignore_index=True).dropna()
    return fd.assign(date=pd.to_datetime(fd.Date, dayfirst=True, format="mixed").dt.strftime("%Y-%m-%d"))


def build_all(out_dir: Path = RAW_FOTMOB_DIR) -> Dict[str, pd.DataFrame]:
    rows: Dict[str, List[Dict]] = {"lineups": [], "events": [], "player_match_stats": [], "shots": [],
                                   "team_match_stats": []}
    for match_id, props in _matches(out_dir):
        rows["lineups"] += parse_lineups(match_id, props)
        rows["events"] += parse_events(match_id, props)
        rows["player_match_stats"] += parse_player_stats(match_id, props)
        rows["shots"] += parse_shots(match_id, props)
        rows["team_match_stats"] += parse_team_stats(match_id, props)
    people, values, career = [], [], []
    for path in sorted((out_dir / "players").glob("*.json.gz")):
        person, person_values, person_career = parse_person(_load(path))
        people.append(person)
        values += person_values
        career += person_career
    frames = {name: pd.DataFrame(r) for name, r in rows.items()}
    frames.update({"people": pd.DataFrame(people), "market_values": pd.DataFrame(values),
                   "career": pd.DataFrame(career)})

    fotmob = pd.read_csv(out_dir / "fotmob_matches.csv")
    ours = pd.read_csv(PROCESSED_DIR / "matches.csv", usecols=["match_id", "date", "home_team_id", "away_team_id"])
    frames["match_crosswalk"] = build_match_crosswalk(fotmob, _football_data(), ours)
    frames["player_crosswalk"] = build_player_crosswalk(frames["player_match_stats"],
                                                        pd.read_csv(PROCESSED_DIR / "player_crosswalk.csv"))
    frames["teams"] = build_teams(fotmob, frames["match_crosswalk"])
    for name, frame in frames.items():
        frame.to_csv(out_dir / f"fotmob_{name}.csv", index=False)
        logger.info("fotmob_%s.csv: %d rows", name, len(frame))
    return frames


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    build_all()
