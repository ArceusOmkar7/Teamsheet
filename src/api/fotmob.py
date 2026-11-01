"""Read-only FotMob explorer: match centre, people (players and coaches), teams and the league shot map.
Inputs: the tables src/data_collection/fotmob_tables.py writes to data/raw/fotmob/.
Outputs: JSON for the explorer's Match centre, Shots and People views.
Decisions: own goals are left out of shot maps and xG (FotMob logs them as a 0-xG shot by the scorer's own team at
its own goal; they are in the events). A blocked shot is FotMob's AttemptSaved with isBlocked. Shots exist from
2020/21 (2,365 matches); earlier seasons show line-ups, events and team statistics only. Match-page injury lists are
never served (historically they were not pre-match data). Coach spells are built from the coach on each line-up,
so they cover EPL league matches from 2010/11 only.
Run: uvicorn src.api.main:app
"""
from functools import lru_cache
import json
import unicodedata

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from src.data_collection.fotmob_fetcher import RAW_FOTMOB_DIR

router = APIRouter(prefix="/explorer/fotmob", tags=["fotmob"])
TABLES = ["matches", "teams", "lineups", "events", "shots", "team_match_stats", "player_match_stats", "people",
          "career", "market_values"]
SHOT_LIMIT = 12000  # one full season is at most ~10,500 shots
SEASON_STATS = {"minutes": "minutes_played", "goals": "goals", "assists": "assists", "xa": "expected_assists",
                "chances_created": "chances_created", "touches_opp_box": "touches_opp_box",
                "defensive_actions": "defensive_actions", "recoveries": "recoveries", "duels_won": "duel_won",
                "saves": "saves"}


def _path(name):
    return RAW_FOTMOB_DIR / f"fotmob_{name}.csv"


def signature():
    return tuple((name, _path(name).stat().st_mtime_ns) for name in TABLES if _path(name).exists())


def records(frame: pd.DataFrame) -> list:
    """JSON-safe rows: NaN becomes null and numpy scalars become Python numbers."""
    return json.loads(frame.to_json(orient="records"))


def scalar(value):
    """A pandas/numpy scalar as a JSON-safe Python value (NaN becomes None)."""
    if value is None or (isinstance(value, (float, np.floating)) and np.isnan(value)):
        return None
    return value.item() if isinstance(value, np.generic) else value


def season_label(season: int) -> str:
    return f"{season}/{str(season + 1)[-2:]}"


def outcome(shots: pd.DataFrame) -> pd.Series:
    return np.where(shots.eventType.eq("Goal"), "Goal", np.where(shots.isBlocked.eq(True), "Blocked",
                    np.where(shots.eventType.eq("AttemptSaved"), "Saved", np.where(shots.eventType.eq("Post"), "Post", "Missed"))))


@lru_cache(maxsize=1)
def load(version):
    missing = [name for name in TABLES if not _path(name).exists()]
    if missing:
        raise HTTPException(503, f"FotMob tables missing ({', '.join(missing)}); run python run.py --ingest-only")
    t = {name: pd.read_csv(_path(name), low_memory=False) for name in TABLES}
    matches = t["matches"].assign(date=lambda d: d.kickoff_utc.str[:10])
    teams = t["teams"].set_index("team_id")
    for side in ("home", "away"):
        matches[f"{side}_code"] = matches[f"{side}_team_id"].map(teams.team_code)
    shots = t["shots"][~t["shots"].isOwnGoal.eq(True)].copy()
    shots["outcome"] = outcome(shots)
    shots = shots.merge(matches[["match_id", "season", "date", "home_team_id", "away_team_id"]], on="match_id")
    shots["against_team_id"] = np.where(shots.teamId.eq(shots.home_team_id), shots.away_team_id, shots.home_team_id)
    # Match xG is FotMob's own team figure. It is below the sum of its shots' xG in ~19% of matches (e.g. a rebound
    # after a save in the same attack); FotMob does not publish the method, so shot sums are labelled separately.
    stats = t["team_match_stats"]
    team_xg = stats[stats.period.eq("All") & stats.group.eq("expected_goals") & stats.key.eq("expected_goals")]
    team_xg = team_xg.drop_duplicates("match_id").set_index("match_id")
    for side in ("home", "away"):
        matches[f"{side}_xg"] = pd.to_numeric(matches.match_id.map(team_xg[side]), errors="coerce")
    for name in ("lineups", "events"):
        t[name]["person_id"] = t[name].person_id.astype("Int64")  # coaches without an id stay missing
    lineups = t["lineups"].merge(matches[["match_id", "season", "date"]], on="match_id")
    stats = t["player_match_stats"].merge(matches[["match_id", "season", "date"]], on="match_id")
    return {
        "matches": matches, "match_index": matches.set_index("match_id"), "teams": teams,
        "lineups": lineups, "lineups_by_match": dict(tuple(lineups.groupby("match_id"))),
        "events_by_match": dict(tuple(t["events"].groupby("match_id"))),
        "shots": shots, "shots_by_match": dict(tuple(shots.groupby("match_id"))),
        "team_stats_by_match": dict(tuple(t["team_match_stats"].groupby("match_id"))),
        "player_stats": stats, "stats_by_person": dict(tuple(stats.groupby("person_id"))),
        "people": t["people"].set_index("person_id"),
        "career_by_person": dict(tuple(t["career"].groupby("person_id"))),
        "values_by_person": dict(tuple(t["market_values"].groupby("person_id"))),
        "coach_spells": coach_spells(lineups[lineups.role.eq("coach")], matches),
    }


def data():
    return load(signature())


def team_ref(d, team_id):
    if team_id not in d["teams"].index:
        return {"id": int(team_id), "name": None, "code": None}
    row = d["teams"].loc[team_id]
    return {"id": int(team_id), "name": scalar(row["name"]), "code": scalar(row.team_code)}


def match_rows(frame: pd.DataFrame) -> list:
    cols = ["match_id", "season", "date", "kickoff_utc", "coverage_level", "home_team_id", "home_team", "home_code",
            "home_score", "home_xg", "away_team_id", "away_team", "away_code", "away_score", "away_xg",
            "home_coach", "away_coach"]
    return records(frame[cols].sort_values("kickoff_utc", ascending=False))


SHOT_COLS = ["match_id", "date", "season", "teamId", "playerId", "playerName", "min", "minAdded", "period", "x", "y",
             "expectedGoals", "expectedGoalsOnTarget", "outcome", "shotType", "situation", "isFromInsideBox",
             "goalCrossedY", "goalCrossedZ"]


def shot_summary(shots: pd.DataFrame) -> dict:
    return {"shots": int(len(shots)), "goals": int(shots.outcome.eq("Goal").sum()),
            "xg": round(float(shots.expectedGoals.sum()), 2),
            "on_target": int(shots.outcome.isin(["Goal", "Saved"]).sum() - shots.isSavedOffLine.eq(True).sum()),
            "by_situation": records(shots.groupby("situation").agg(shots=("id", "size"),
                                    goals=("outcome", lambda s: int(s.eq("Goal").sum())),
                                    xg=("expectedGoals", "sum")).round(2).reset_index().sort_values("shots", ascending=False))}


@router.get("/options")
def options():
    d = data()
    m = d["matches"]
    shot_seasons = sorted(d["shots"].season.unique().tolist())
    return {"seasons": [{"season": int(s), "label": season_label(int(s)), "matches": int(n),
                         "with_shots": int(d["shots"][d["shots"].season.eq(s)].match_id.nunique())}
                        for s, n in m.groupby("season").size().sort_index(ascending=False).items()],
            "teams": records(d["teams"].reset_index().rename(columns={"team_id": "id", "team_code": "code"})),
            "shot_seasons": [int(s) for s in shot_seasons if d["shots"][d["shots"].season.eq(s)].match_id.nunique() >= 100],
            "totals": {"matches": int(len(m)), "shots": int(len(d["shots"])), "people": int(len(d["people"]))},
            "situations": sorted(d["shots"].situation.dropna().unique().tolist()),
            "shot_types": sorted(d["shots"].shotType.dropna().unique().tolist())}


@router.get("/matches")
def matches(season: int = Query(...), team: int | None = None):
    m = data()["matches"]
    m = m[m.season.eq(season)]
    if team is not None:
        m = m[m.home_team_id.eq(team) | m.away_team_id.eq(team)]
    return {"season": season, "rows": match_rows(m)}


@router.get("/matches/{match_id}")
def match(match_id: int):
    d = data()
    if match_id not in d["match_index"].index:
        raise HTTPException(404, "No FotMob match with that id")
    row = d["match_index"].loc[match_id]
    lineups = d["lineups_by_match"].get(match_id, pd.DataFrame())
    sides = {}
    for side in ("home", "away"):
        part = lineups[lineups.side.eq(side)] if len(lineups) else lineups
        coach = part[part.role.eq("coach")] if len(part) else part
        sides[side] = {**team_ref(d, row[f"{side}_team_id"]), "score": int(row[f"{side}_score"]),
                       "xg": None if pd.isna(row[f"{side}_xg"]) else round(float(row[f"{side}_xg"]), 2),
                       "formation": None if part.empty or part.formation.isna().all() else scalar(part.formation.dropna().iloc[0]),
                       "coach": records(coach[["person_id", "name"]])[0] if len(coach) else None,
                       "starters": records(part[part.role.eq("starter")].drop(columns=["season", "date"])) if len(part) else [],
                       "subs": records(part[part.role.eq("sub")].drop(columns=["season", "date"])) if len(part) else []}
    stats = d["team_stats_by_match"].get(match_id)
    shots = d["shots_by_match"].get(match_id, d["shots"].iloc[:0])
    events = d["events_by_match"].get(match_id)
    return {"match_id": match_id, "season": int(row.season), "season_label": season_label(int(row.season)),
            "kickoff_utc": scalar(row.kickoff_utc), "coverage_level": scalar(row.coverage_level),
            "home": sides["home"], "away": sides["away"],
            "events": records(events.sort_values(["minute", "added"])) if events is not None else [],
            "shots": records(shots[SHOT_COLS].sort_values(["min", "minAdded"])),
            "team_stats": records(stats) if stats is not None else []}


@router.get("/people")
def people(q: str = Query("", max_length=60), limit: int = Query(20, ge=1, le=50)):
    d = data()
    if len(q.strip()) < 2:
        return {"rows": []}
    p = d["people"]
    hit = p[p.name.str.contains(q.strip(), case=False, na=False, regex=False)]
    rows = []
    for person_id, person in hit.iterrows():
        appearances = d["stats_by_person"].get(person_id)
        last = d["lineups"][d["lineups"].person_id.eq(person_id)].date.max() if bool(person.is_coach) else (
            appearances.date.max() if appearances is not None else None)
        rows.append({"person_id": int(person_id), "name": scalar(person["name"]), "is_coach": bool(person.is_coach),
                     "position": scalar(person.primary_position),
                     "appearances": 0 if appearances is None else int(len(appearances)), "last_match": scalar(last)})
    rows.sort(key=lambda r: (r["last_match"] or ""), reverse=True)
    return {"rows": rows[:limit]}


def _normalise_name(name):
    if not isinstance(name, str):
        return ""
    return "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c)).lower().strip()


def coach_spells(coach_rows: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """Consecutive league matches with the same coach for one team, with W/D/L. Built over every team's full coach
    history, then filtered by callers, so an interim coach's match ends the spell it interrupts. Coaches are keyed
    by FotMob coach id, because names vary in spelling (Jose/José Mourinho, Pep/Josep Guardiola); a name-only row
    (some early seasons) takes the id seen with the same accent-stripped name, else that name."""
    rows = coach_rows.merge(matches[["match_id", "home_score", "away_score", "kickoff_utc"]], on="match_id")
    rows = rows.sort_values(["team_id", "kickoff_utc"])
    goals_for = np.where(rows.side.eq("home"), rows.home_score, rows.away_score)
    goals_against = np.where(rows.side.eq("home"), rows.away_score, rows.home_score)
    rows = rows.assign(points=np.select([goals_for > goals_against, goals_for == goals_against], [3, 1], 0))
    norm = rows.name.map(_normalise_name)
    ids = dict(zip(norm[rows.person_id.notna()], rows.person_id[rows.person_id.notna()]))
    rows["key"] = [f"id:{int(i)}" if pd.notna(i) else (f"id:{int(ids[n])}" if n in ids else f"name:{n}")
                   for n, i in zip(norm, rows.person_id)]
    rows["spell"] = (rows.key.ne(rows.groupby("team_id").key.shift())
                     | rows.team_id.ne(rows.team_id.shift())).cumsum()
    out = rows.groupby("spell").agg(person_id=("person_id", "max"), name=("name", "first"), team_id=("team_id", "first"),
                                    first_match=("date", "min"), last_match=("date", "max"), matches=("match_id", "size"),
                                    wins=("points", lambda s: int(s.eq(3).sum())), draws=("points", lambda s: int(s.eq(1).sum())),
                                    losses=("points", lambda s: int(s.eq(0).sum())), points=("points", "sum"))
    out["points_per_game"] = (out.points / out.matches).round(2)
    return out.sort_values("first_match", ascending=False).reset_index(drop=True)


@router.get("/people/{person_id}")
def person(person_id: int):
    d = data()
    if person_id not in d["people"].index:
        raise HTTPException(404, "No FotMob person with that id")
    p = d["people"].loc[person_id]
    career = d["career_by_person"].get(person_id)
    values = d["values_by_person"].get(person_id)
    out = {"person_id": person_id, "name": scalar(p["name"]), "is_coach": bool(p.is_coach),
           "birth_date": scalar(p.birth_date), "height_cm": None if pd.isna(p.height_cm) else int(p.height_cm),
           "preferred_foot": scalar(p.preferred_foot), "country": scalar(p.country),
           "position": scalar(p.primary_position),
           "career": records(career.sort_values("start_date", ascending=False)) if career is not None else [],
           "market_values": records(values[["date", "value", "lower_bound", "upper_bound", "currency", "team_id"]]
                                    .sort_values("date")) if values is not None else []}
    if out["is_coach"]:
        spells = records(d["coach_spells"][d["coach_spells"].person_id.eq(person_id)])
        for s in spells:
            s["team"] = team_ref(d, s["team_id"])
        return {**out, "spells": spells}
    stats = d["stats_by_person"].get(person_id, d["player_stats"].iloc[:0])
    shots = d["shots"][d["shots"].playerId.eq(person_id)]
    seasons = []
    for season, part in stats.groupby("season"):
        played = part[part.minutes_played.fillna(0) > 0]
        season_shots = shots[shots.season.eq(season)]
        row = {"season": int(season), "label": season_label(int(season)), "appearances": int(len(played)),
               "teams": [team_ref(d, t) for t in played.team_id.dropna().unique()],
               "rating": None if played.rating_title.isna().all() else round(float(played.rating_title.mean()), 2),
               "shots": int(len(season_shots)) if len(season_shots) or season >= 2020 else None,
               "xg": round(float(season_shots.expectedGoals.sum()), 2) if season >= 2020 else None}
        for key, col in SEASON_STATS.items():
            row[key] = None if col not in played or played[col].isna().all() else round(float(played[col].sum()), 2)
        seasons.append(row)
    matches = stats.merge(d["matches"][["match_id", "home_team_id", "away_team_id", "home_score", "away_score"]], on="match_id")
    matches = matches.assign(opponent_id=np.where(matches.team_id.eq(matches.home_team_id), matches.away_team_id, matches.home_team_id))
    recent = matches.sort_values("date", ascending=False)[["match_id", "date", "season", "team_id", "opponent_id", "home_team_id",
                                                           "home_score", "away_score", "minutes_played", "goals", "assists",
                                                           "rating_title"]]
    return {**out, "seasons": sorted(seasons, key=lambda r: r["season"], reverse=True), "matches": records(recent),
            "shots": records(shots[SHOT_COLS])}


@router.get("/teams/{team_id}")
def team(team_id: int, season: int | None = None):
    """A club's season; without a season, its latest Premier League season."""
    d = data()
    if team_id not in d["teams"].index:
        raise HTTPException(404, "No FotMob team with that id")
    m = d["matches"]
    played = m[m.home_team_id.eq(team_id) | m.away_team_id.eq(team_id)]
    season = int(played.season.max()) if season is None else season
    games = played[played.season.eq(season)]
    if games.empty:
        raise HTTPException(404, "That team has no league matches in that season")
    home = games.home_team_id.eq(team_id)
    games = games.assign(venue=np.where(home, "H", "A"), opponent_id=np.where(home, games.away_team_id, games.home_team_id),
                         goals_for=np.where(home, games.home_score, games.away_score),
                         goals_against=np.where(home, games.away_score, games.home_score),
                         xg_for=np.where(home, games.home_xg, games.away_xg), xg_against=np.where(home, games.away_xg, games.home_xg),
                         coach=np.where(home, games.home_coach, games.away_coach)).sort_values("kickoff_utc")
    shots = d["shots"][d["shots"].season.eq(season)]
    shots_for, shots_against = shots[shots.teamId.eq(team_id)], shots[shots.against_team_id.eq(team_id)]
    stats = d["player_stats"]
    squad = stats[stats.season.eq(season) & stats.team_id.eq(team_id) & stats.minutes_played.fillna(0).gt(0)]
    player_xg = shots_for.groupby("playerId").expectedGoals.sum()
    squad = squad.groupby("person_id").agg(name=("name", "last"), appearances=("match_id", "size"),
                                           minutes=("minutes_played", "sum"), goals=("goals", "sum"),
                                           assists=("assists", "sum"), rating=("rating_title", "mean")).reset_index()
    squad["xg"] = squad.person_id.map(player_xg).round(2) if season >= 2020 else None
    squad["rating"] = squad.rating.round(2)
    spells = records(d["coach_spells"][d["coach_spells"].team_id.eq(team_id)])
    return {"team": team_ref(d, team_id), "season": season, "season_label": season_label(season),
            "seasons": sorted({int(s) for s in played.season}, reverse=True),
            "matches": [{**r, "opponent": team_ref(d, r["opponent_id"])} for r in records(
                games[["match_id", "date", "venue", "opponent_id", "goals_for", "goals_against", "xg_for", "xg_against", "coach"]])],
            "shots_for": records(shots_for[SHOT_COLS]), "shots_against": records(shots_against[SHOT_COLS]),
            "summary_for": shot_summary(shots_for), "summary_against": shot_summary(shots_against),
            "squad": records(squad.sort_values("minutes", ascending=False)), "coaches": spells}


@router.get("/shots")
def shot_explorer(season: int = Query(...), team: int | None = None, against: bool = False, person: int | None = None,
                  situation: str | None = None, shot_type: str | None = None, outcome_filter: str | None = Query(None, alias="outcome")):
    s = data()["shots"]
    s = s[s.season.eq(season)]
    if team is not None:
        s = s[s.against_team_id.eq(team)] if against else s[s.teamId.eq(team)]
    if person is not None:
        s = s[s.playerId.eq(person)]
    if situation:
        s = s[s.situation.eq(situation)]
    if shot_type:
        s = s[s.shotType.eq(shot_type)]
    if outcome_filter:
        s = s[s.outcome.eq(outcome_filter)]
    # Columnar and rounded: a full season is ~10k shots, so row objects would be several MB.
    top = s.head(SHOT_LIMIT)
    columns = {"x": top.x.round(1), "y": top.y.round(1), "xg": top.expectedGoals.round(3),
               "goal_crossed_y": top.goalCrossedY.round(2), "goal_crossed_z": top.goalCrossedZ.round(2), "outcome": top.outcome,
               "situation": top.situation, "shot_type": top.shotType, "player_id": top.playerId,
               "player": top.playerName, "team_id": top.teamId, "match_id": top.match_id, "minute": top["min"]}
    return {"season": season, "matched": int(len(s)), "truncated": bool(len(s) > SHOT_LIMIT),
            "summary": shot_summary(s), "columns": {k: json.loads(v.to_json(orient="values")) for k, v in columns.items()}}
