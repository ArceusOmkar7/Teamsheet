"""Source-linked display identities; independent of prediction features and weights."""
import csv
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import gzip
import json

from fastapi import APIRouter, Query

from src.data_collection.fotmob_fetcher import RAW_FOTMOB_DIR
from src.utils.config import BASE_DIR

router = APIRouter(prefix="/presentation", tags=["presentation"])
FPL_PATH = BASE_DIR / "data/raw/availability/fpl_bootstrap_raw.json"
REEP_PATH = BASE_DIR / "data/raw/reep/reep_player_keys.csv"


def rows(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def person_id(value):
    try:
        number = float(value)
        return str(int(number)) if number > 0 and number.is_integer() else None
    except (ValueError, TypeError, OverflowError):
        return None


def signature():
    paths = [RAW_FOTMOB_DIR / f"fotmob_{name}.csv" for name in ("teams", "matches", "player_crosswalk")]
    paths.extend([FPL_PATH, REEP_PATH])
    return tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in paths if p.exists())


@lru_cache(maxsize=1)
def identities(version):
    teams = rows(RAW_FOTMOB_DIR / "fotmob_teams.csv")
    clubs = {}
    for team in teams:
        tid = person_id(team["team_id"])
        if tid:
            club = {"id": int(tid), "name": team["name"],
                    "badge": f"https://images.fotmob.com/image_resources/logo/teamlogo/{tid}.png"}
            for key in (tid, team["team_code"], team["name"]):
                clubs[key] = club
    # Link through stable Opta codes, never a recycled season-specific FPL id or a name guess.
    fpl = {}
    if FPL_PATH.exists():
        try:
            payload = json.loads(FPL_PATH.read_text(encoding="utf-8"))
            for player in payload.get("elements", []):
                code = person_id(player.get("code"))
                photo = str(player.get("photo", "")).split(".")[0]
                if code and photo == code:
                    fpl[code] = f"https://resources.premierleague.com/premierleague/photos/players/110x140/p{code}.png"
        except (ValueError, OSError):
            pass
    links, candidates, opta_people = {}, {}, {}
    for row in rows(RAW_FOTMOB_DIR / "fotmob_player_crosswalk.csv"):
        pid = person_id(row.get("person_id"))
        if not pid:
            continue
        fm = f"FM_{pid}"
        opta = person_id(row.get("opta_id"))
        if opta:
            opta_people.setdefault(opta, set()).add(pid)
        if opta in fpl:
            links[fm] = {"fotmob_id": int(pid), "fallback": fpl[opta]}
        understat = row.get("understat_id", "")
        uid = person_id(understat.removeprefix("UND_"))
        if uid:
            candidates.setdefault(f"UND_{uid}", set()).add(pid)
    # The source register retains departed players absent from today's FPL crosswalk.
    for row in rows(REEP_PATH):
        uid, opta = person_id(row.get("key_understat")), person_id(row.get("key_opta_numeric"))
        if uid and opta in opta_people:
            candidates.setdefault(f"UND_{uid}", set()).update(opta_people[opta])
    for alias, ids in candidates.items():
        if len(ids) == 1:
            pid = next(iter(ids))
            links[alias] = {"fotmob_id": int(pid), "fallback": links.get(f"FM_{pid}", {}).get("fallback")}
    return {"clubs": clubs, "people": links}


@router.get("/identities")
def get_identities():
    return identities(signature())


def coach(name, pid, observed_at, scope):
    return {"name": name, "person_id": person_id(pid), "observed_at": observed_at, "scope": scope}


def manager_for(team_id, opponent_id, day, now):
    """Exact historical match coach, or a fresh dated roster for a live matchup."""
    if day >= now.date():
        captures = []
        for path in (RAW_FOTMOB_DIR / "roster_snapshots" / str(team_id)).glob("*.json.gz"):
            try:
                stamp = datetime.strptime(path.name.removesuffix(".json.gz"), "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=timezone.utc)
                if now - timedelta(days=7) <= stamp <= now:
                    captures.append((stamp, path))
            except ValueError:
                continue
        if captures:
            stamp, path = max(captures)
            try:
                with gzip.open(path, "rt", encoding="utf-8") as stream:
                    payload = json.load(stream)
                data = payload["page"]["fallback"][f"team-{team_id}"]
                if int(payload["team_id"]) == team_id and int(data["details"]["id"]) == team_id:
                    for group in data["squad"]["squad"]:
                        if group["title"] == "coach" and group["members"]:
                            member = group["members"][0]
                            return coach(member["name"], member.get("id"), stamp.isoformat(), "current_roster")
            except (ValueError, KeyError, TypeError, OSError):
                pass
    observations = []
    for match in match_history(signature()):
        match_day = match["kickoff_utc"][:10]
        for side, other in (("home", "away"), ("away", "home")):
            if person_id(match[f"{side}_team_id"]) != str(team_id):
                continue
            name = match.get(f"{side}_coach")
            if not name or match_day > day.isoformat():
                continue
            exact = match_day == day.isoformat() and person_id(match[f"{other}_team_id"]) == str(opponent_id)
            if exact and day < now.date():
                return coach(name, match.get(f"{side}_coach_id"), match["kickoff_utc"], "match_record")
            # A same-day played record must not masquerade as pre-match knowledge.
            if match_day < min(day, now.date()).isoformat():
                observations.append((match["kickoff_utc"], name, match.get(f"{side}_coach_id")))
    if observations:
        stamp, name, pid = max(observations)
        return coach(name, pid, stamp, "last_recorded")
    return None


@lru_cache(maxsize=1)
def match_history(version):
    return rows(RAW_FOTMOB_DIR / "fotmob_matches.csv")


@router.get("/managers")
def get_managers(home: str = Query(..., max_length=80), away: str = Query(..., max_length=80),
                 on: date = Query(...)):
    clubs = identities(signature())["clubs"]
    now = datetime.now(timezone.utc)
    home_id, away_id = clubs.get(home, {}).get("id"), clubs.get(away, {}).get("id")
    return {"home": manager_for(home_id, away_id, on, now) if home_id else None,
            "away": manager_for(away_id, home_id, on, now) if away_id else None}
