"""Dated FotMob squad and availability evidence, separate from learned selection.

Only immutable roster captures and pre-kickoff match snapshots are eligible.
The append-only unavailable CSV cannot represent a later empty/cleared list.
"""
import gzip
import hashlib
import json
from pathlib import Path

import pandas as pd

ROSTER_MAX_AGE = pd.Timedelta(days=7)
MATCH_MAX_AGE = pd.Timedelta(days=7)
NEXT_FIXTURE_WINDOW = pd.Timedelta(days=10)


def read_json(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def evidence_token(directory):
    """Cheap cache version; capture timestamps remain the authority for information cutoffs."""
    root = Path(directory)
    paths = sorted([*(root / "roster_snapshots").glob("*/*.json.gz"),
                    *(root / "snapshots").glob("*/*.json.gz")])
    records = []
    for path in paths:
        stat = path.stat()
        records.append(f"{path.relative_to(root).as_posix()}:{stat.st_size}:{stat.st_mtime_ns}")
    return hashlib.sha256(("eligibility-v1\n" + "\n".join(records)).encode()).hexdigest()


def position_role(member):
    position = int(member.get("positionId", 2))
    if position == 0:
        return "GK"
    if position == 1:
        codes = str(member.get("positionIdsDesc", ""))
        return "FB_WB" if any(code in codes.split(",") for code in ["RB", "LB", "RWB", "LWB"]) else "CB"
    return "CM" if position == 2 else "ST"


def roster_members(payload, team):
    data = payload["page"]["fallback"][f"team-{team}"]
    if int(data["details"]["id"]) != team or int(payload["team_id"]) != team:
        raise ValueError("Roster team identity mismatch")
    groups = data["squad"]["squad"]
    members = {}
    for group in groups:
        if group["title"] == "coach":
            continue
        for person in group["members"]:
            pid = int(person["id"])
            if pid <= 0 or pid in members:
                raise ValueError("Invalid or duplicate roster identity")
            members[pid] = person
    if len(members) < 11 or not any(position_role(p) == "GK" for p in members.values()):
        raise ValueError("Incomplete full-squad roster")
    return members


class Eligibility:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.token = None
        self._refresh()

    def _refresh(self):
        token = evidence_token(self.directory)
        if token == self.token:
            return
        self.token = token
        self.rosters = {}
        for path in (self.directory / "roster_snapshots").glob("*/*.json.gz"):
            stamp = pd.Timestamp(path.name.removesuffix(".json.gz"))
            self.rosters.setdefault(int(path.parent.name), []).append((stamp, path))
        for captures in self.rosters.values():
            captures.sort(key=lambda item: item[0])
        self.match_captures = []
        for path in (self.directory / "snapshots").glob("*/*.json.gz"):
            self.match_captures.append((pd.Timestamp(path.name.removesuffix(".json.gz")), path))

    def resolve(self, team, forecast_date, known_at, live, opponent=None, hypothetical=False):
        """Return a full-squad whitelist (None for uncovered history), exclusions and provenance."""
        self._refresh()
        known_at = pd.Timestamp(known_at).tz_convert("UTC")
        context = {"status": "historical", "forecast_date": forecast_date, "historical": not live,
                   "evidence_token": self.token,
                   "roster_as_of": None, "availability_as_of": None,
                   "excluded": [], "notes": []}
        members, roster_stamp = None, None
        captures = [(stamp, path) for stamp, path in self.rosters.get(team, []) if stamp <= known_at]
        if captures:
            roster_stamp, path = captures[-1]
            try:
                payload = read_json(path)
                if pd.Timestamp(payload["fetched_at_utc"]) != roster_stamp:
                    raise ValueError("Roster capture time mismatch")
                if known_at - roster_stamp > ROSTER_MAX_AGE:
                    raise ValueError("Roster older than seven days")
                members = roster_members(payload, team)
                context.update(status="verified", roster_as_of=roster_stamp.isoformat())
            except (ValueError, KeyError, TypeError, OSError) as exc:
                context["notes"].append(f"Squad verification failed: {exc}.")
        if members is None and live:
            context["status"] = "withheld"
            context["notes"].append("No fresh verified squad roster; the predicted XI is withheld.")
            return {}, {}, context

        blocked = {}
        if members is not None:
            for pid, person in members.items():
                if person.get("injured") or person.get("injury"):
                    blocked[pid] = {"person_id": pid, "name": person["name"], "reason": "injury"}
                elif person.get("suspended") or person.get("suspension"):
                    blocked[pid] = {"person_id": pid, "name": person["name"], "reason": "suspension"}
            context["availability_as_of"] = roster_stamp.isoformat()

        # Select the newest complete capture for the exact fixture; an empty list clears an old list.
        fixtures = {}
        for stamp, path in self.match_captures:
            if stamp > known_at or known_at - stamp > MATCH_MAX_AGE:
                continue
            payload = read_json(path)
            general = payload.get("general") or {}
            kickoff = pd.Timestamp(general.get("matchTimeUTCDate"))
            if pd.isna(kickoff) or stamp >= kickoff or general.get("started"):
                continue
            sides = (payload.get("content") or {}).get("lineup") or {}
            home, away = sides.get("homeTeam") or {}, sides.get("awayTeam") or {}
            ids = {home.get("id"), away.get("id")}
            if team not in ids:
                continue
            requested_pair = opponent is None or opponent in ids
            # Live custom pairings can use their forthcoming fixture; historical forecasts must match the day.
            exact_day = kickoff.strftime("%Y-%m-%d") == forecast_date
            upcoming = live and kickoff > known_at and kickoff - known_at <= NEXT_FIXTURE_WINDOW
            if not ((requested_pair and (exact_day or (upcoming and opponent is not None))) or (hypothetical and upcoming)):
                continue
            side = home if home.get("id") == team else away
            if not isinstance(side.get("unavailable"), list):
                continue
            key = str(general.get("matchId"))
            if key not in fixtures or stamp > fixtures[key][0]:
                fixtures[key] = (stamp, kickoff, side["unavailable"], requested_pair)
        if fixtures:
            matching = [item for item in fixtures.values() if item[3]]
            stamp, kickoff, unavailable, requested_pair = min(matching or list(fixtures.values()), key=lambda item: item[1])
            if roster_stamp is None or stamp >= roster_stamp:
                blocked = {}
            for person in unavailable:
                reason = str((person.get("unavailability") or {}).get("type", "")).lower()
                if reason not in {"injury", "suspension"}:
                    continue
                if roster_stamp is not None and stamp < roster_stamp and reason == "injury":
                    continue  # A newer full-squad injury status supersedes the older injury list.
                blocked[int(person["id"])] = {"person_id": int(person["id"]), "name": person["name"], "reason": reason}
            context.update(availability_as_of=max(stamp, roster_stamp or stamp).isoformat(),
                           availability_fixture=kickoff.isoformat())
            if not requested_pair:
                context["notes"].append("For this hypothetical pairing, availability uses the club's next recorded league fixture.")
        else:
            context["notes"].append("No dated availability list for this fixture; match-specific suspensions are unverified.")
        if members is None:
            context["notes"].append("Historical squad pool uses earlier league lineups; no current roster was applied.")
        context["excluded"] = list(blocked.values())
        return members, blocked, context
