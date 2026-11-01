"""
src/data_collection/fotmob_fetcher.py
=====================================
Resumable, parallel FotMob scraper for EPL fixtures, match pages, team pages and (optionally) player pages.

Inputs:  FotMob Next.js page data (/_next/data/{buildId}/...json, the same JSON the HTML pages embed as
         __NEXT_DATA__): season fixture lists, /match/{id}, /teams/{id}/overview and /players/{id}.
Outputs: gzipped pageProps cached under data/raw/fotmob/ (fixtures/, matches/, teams/, players/) and
           fotmob_matches.csv  match_id, season, kickoff_utc, home/away team id + name, score,
                               coverage_level, home/away coach id + name

Design decisions:
  - FotMob's Terms of Use forbid scraping and bulk retrieval; the user decided on 2026-10-29 to scrape for
    educational use and accepts responsibility (projectmem). robots.txt disallows /api/* (and
    pub.fotmob.com entirely), so only page data routes are used, never /api/*.
  - /matches/{slug}/{code}#{id} links do not identify a match server-side (the fragment is never sent);
    /match/{id} does, and every cached match is checked to carry the requested id.
  - The data route needs the site's buildId, read from the home page; a 404 refreshes it once (a deploy
    changes it) and only a 404 under a fresh buildId counts as missing.
  - WORKERS parallel workers (each with its own session) are the rate limit: 8 measured 5.4 pages/s with
    no errors on 29 Oct 2026, so ~6,460 EPL matches take about 20 minutes. 429/5xx/network errors are
    retried with capped exponential backoff + jitter; a 403 raises BlockedError and stops every worker.
  - Finished matches and completed seasons are cached forever; the last season's fixture list and the
    team pages are refetched every run because they change. Delete a cache file to refetch it.
  - Historical 'unavailable' lists on match pages are not pre-match data (updated after kickoff or
    replaced by later lists), so nothing here treats them as such. --snapshot instead saves the pages of
    upcoming, not-yet-started matches with our own fetch time (snapshots/{match_id}/{fetched_at}.json.gz)
    and appends their unavailable players to fotmob_unavailable_snapshots.csv: forward-only injury data.

Run: python -m src.data_collection.fotmob_fetcher [first_season] [last_season] [--players]
     e.g. python -m src.data_collection.fotmob_fetcher 2010 2026   (2010 = 2010/11)
     python -m src.data_collection.fotmob_fetcher --snapshot [days_ahead]   (default 3)
"""

import gzip
import json
import logging
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

import pandas as pd
import requests

from src.utils.config import RAW_DIR

logger = logging.getLogger(__name__)

BASE_URL = "https://www.fotmob.com"
RAW_FOTMOB_DIR = RAW_DIR / "fotmob"
LEAGUE_ID = 47  # Premier League
FIRST_SEASON = 2010
LAST_SEASON = 2026
USER_AGENT = "Mozilla/5.0 (football_pred research scraper, educational, non-commercial)"
REQUEST_TIMEOUT_SECONDS = 30
WORKERS = 8  # concurrency cap is the rate limit (measured 5.4 pages/s, no 429s)
MAX_RETRIES = 4
BACKOFF_BASE_SECONDS = 5.0
BACKOFF_CAP_SECONDS = 120.0
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

BUILD_ID_RE = re.compile(r'"buildId":"([^"]+)"')


class IngestionError(RuntimeError):
    """Raised when one or more FotMob resources could not be fetched or validated."""


class BlockedError(IngestionError):
    """Raised on a 403: possible bot check, stop and ask the user."""


class MissingPageError(IngestionError):
    """Raised on a 404 under a fresh buildId: FotMob has no page for this id (a source gap)."""


def season_label(season: int) -> str:
    return f"{season}/{season + 1}"


class FotmobClient:
    """Thread-safe GET of FotMob page data with per-thread sessions and a shared, refreshable buildId."""

    def __init__(self, session_factory: Callable[[], requests.Session] = requests.Session,
                 sleep: Callable[[float], None] = time.sleep):
        self.session_factory = session_factory
        self.sleep = sleep
        self._local = threading.local()
        self._lock = threading.Lock()
        self.build_id: Optional[str] = None

    def _session(self) -> requests.Session:
        if not hasattr(self._local, "session"):
            self._local.session = self.session_factory()
            self._local.session.headers.update({"User-Agent": USER_AGENT})
        return self._local.session

    def _get(self, url: str, params: Optional[Dict] = None) -> requests.Response:
        last_error: Optional[str] = None
        for attempt in range(MAX_RETRIES):
            try:
                res = self._session().get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_error = repr(exc)
            else:
                if res.status_code in (200, 404):
                    return res
                if res.status_code == 403:
                    raise BlockedError(f"403 for {url}: possible bot check, stop and ask the user")
                if res.status_code not in RETRYABLE_STATUS:
                    raise IngestionError(f"HTTP {res.status_code} for {url}")
                last_error = f"HTTP {res.status_code}"
                retry_after = res.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    self.sleep(min(float(retry_after), BACKOFF_CAP_SECONDS))  # server-requested backoff
                    continue
            delay = min(BACKOFF_CAP_SECONDS, BACKOFF_BASE_SECONDS * 2 ** attempt) * random.uniform(0.5, 1.0)
            logger.warning("FotMob %s failed (%s); retry %d in %.0fs", url, last_error, attempt + 1, delay)
            self.sleep(delay)  # retry backoff
        raise IngestionError(f"{url} failed after {MAX_RETRIES} attempts: {last_error}")

    def _refresh_build_id(self, stale: Optional[str]) -> str:
        with self._lock:
            if self.build_id is None or self.build_id == stale:
                match = BUILD_ID_RE.search(self._get(BASE_URL + "/").text)
                if not match:
                    raise BlockedError("no buildId on the FotMob home page (possible bot check)")
                self.build_id = match.group(1)
            return self.build_id

    def page_props(self, route: str, params: Optional[Dict] = None) -> Dict:
        """pageProps for a page route such as 'match/840061'."""
        build_id = self.build_id or self._refresh_build_id(None)
        for refreshed in (False, True):
            res = self._get(f"{BASE_URL}/_next/data/{build_id}/{route}.json", params)
            if res.status_code == 200:
                try:
                    return res.json()["pageProps"]
                except (ValueError, KeyError) as exc:
                    raise BlockedError(f"unexpected response for {route} (possible bot check): {exc!r}")
            if refreshed:
                break
            fresh = self._refresh_build_id(build_id)
            if fresh == build_id:
                break
            build_id = fresh
        raise MissingPageError(f"404 for {route}")


def _read_cache(path: Path) -> Optional[Dict]:
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _write_cache(path: Path, data: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    tmp.replace(path)


def fetch_fixtures(client: FotmobClient, season: int, out_dir: Path, refresh: bool) -> List[Dict]:
    path = out_dir / "fixtures" / f"{season}.json.gz"
    props = None if refresh else _read_cache(path)
    if props is None:
        props = client.page_props(f"leagues/{LEAGUE_ID}/fixtures/premier-league",
                                  {"id": LEAGUE_ID, "tab": "fixtures", "season": season_label(season)})
        selected = props.get("details", {}).get("selectedSeason")
        if selected != season_label(season):
            raise IngestionError(f"fixtures for {season_label(season)} returned season {selected!r}")
        _write_cache(path, props)
    return props["fixtures"]["allMatches"]


def _validate_match(match_id: str):
    def check(props: Dict) -> None:
        general = props.get("general") or {}
        if str(general.get("matchId")) != match_id or not general.get("finished"):
            raise IngestionError(f"match {match_id}: page has match {general.get('matchId')} "
                                 f"finished={general.get('finished')}")
    return check


def _validate_team(team_id: str):
    def check(props: Dict) -> None:
        if f"team-{team_id}" not in (props.get("fallback") or {}):
            raise IngestionError(f"team {team_id}: no team-{team_id} payload")
    return check


def _validate_player(player_id: str):
    def check(props: Dict) -> None:
        if props.get("data") is None:  # FotMob has no profile (12 of 3,822 EPL people on 29 Oct 2026)
            raise MissingPageError(f"player {player_id}: no profile on FotMob")
        if str((props.get("data") or {}).get("id")) != player_id:
            raise IngestionError(f"player {player_id}: page has player {(props.get('data') or {}).get('id')}")
    return check


def fetch_pages(client: FotmobClient, kind: str, ids: Iterable[str], route: Callable[[str], str],
                validate: Callable[[str], Callable[[Dict], None]], out_dir: Path, workers: int,
                refresh: bool = False) -> Tuple[List[Dict], List[Dict]]:
    """Parallel cached fetch of one page per id; a block stops every worker. Returns (failures, missing):
    missing are ids FotMob has no page for, failures are everything else that went wrong."""
    todo = sorted({str(i) for i in ids if refresh or not (out_dir / kind / f"{i}.json.gz").exists()})
    blocked, lock = threading.Event(), threading.Lock()
    failures: List[Dict] = []
    missing: List[Dict] = []
    done = [0]

    def run(page_id: str) -> None:
        if blocked.is_set():
            return
        try:
            props = client.page_props(route(page_id))
            validate(page_id)(props)
            _write_cache(out_dir / kind / f"{page_id}.json.gz", props)
            if kind == "teams":
                fetched = datetime.now(timezone.utc)
                stamp = fetched.strftime("%Y%m%dT%H%M%S.%fZ")
                _write_cache(out_dir / "roster_snapshots" / page_id / f"{stamp}.json.gz",
                             {"team_id": int(page_id), "fetched_at_utc": fetched.isoformat(), "page": props})
        except BlockedError:
            blocked.set()
            raise
        except MissingPageError as exc:
            with lock:
                missing.append({"kind": kind, "id": page_id, "error": str(exc)})
        except (IngestionError, KeyError, TypeError) as exc:
            with lock:
                failures.append({"kind": kind, "id": page_id, "error": str(exc)})
        with lock:
            done[0] += 1
            if done[0] % 500 == 0:
                logger.info("%s %d/%d (failures %d)", kind, done[0], len(todo), len(failures))

    logger.info("%s: %d to fetch with %d workers", kind, len(todo), workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run, page_id) for page_id in todo]
        errors = [f.exception() for f in futures if f.exception() is not None]
    if errors:
        raise errors[0]
    return failures, missing


def parse_match(props: Dict, season: int) -> Dict:
    general, header = props["general"], props["header"]
    lineup = (props.get("content") or {}).get("lineup") or {}
    teams = header["teams"]
    row = {"match_id": int(general["matchId"]), "season": season, "kickoff_utc": general["matchTimeUTCDate"],
           "coverage_level": general.get("coverageLevel")}
    for side, team, key in (("home", teams[0], "homeTeam"), ("away", teams[1], "awayTeam")):
        coach = (lineup.get(key) or {}).get("coach") or {}
        row.update({f"{side}_team_id": team["id"], f"{side}_team": team["name"], f"{side}_score": team.get("score"),
                    f"{side}_coach_id": coach.get("id"), f"{side}_coach": coach.get("name")})
    return row


def _lineup_people(props: Dict) -> set:
    lineup = (props.get("content") or {}).get("lineup") or {}
    people = set()
    for key in ("homeTeam", "awayTeam"):
        team = lineup.get(key) or {}
        for group in ("starters", "subs"):
            people.update(str(p["id"]) for p in team.get(group) or [] if p.get("id"))
        if (team.get("coach") or {}).get("id"):
            people.add(str(team["coach"]["id"]))
    return people


def fetch_all(first_season: int = FIRST_SEASON, last_season: int = LAST_SEASON, players: bool = False,
              client: Optional[FotmobClient] = None, out_dir: Path = RAW_FOTMOB_DIR,
              workers: int = WORKERS) -> pd.DataFrame:
    """Fetches fixtures, finished matches, current team pages (and optionally player and coach pages)
    for the seasons and writes fotmob_matches.csv."""
    client = client or FotmobClient()
    finished: Dict[str, int] = {}
    team_ids = set()
    for season in range(first_season, last_season + 1):
        fixtures = fetch_fixtures(client, season, out_dir, refresh=season == last_season)
        # Abandoned matches are marked finished and cancelled (e.g. Bournemouth v Luton, 16 Dec 2023).
        season_finished = [m["id"] for m in fixtures
                           if m["status"].get("finished") and not m["status"].get("cancelled")]
        finished.update({str(i): season for i in season_finished})
        if season == last_season:
            team_ids = {m["home"]["id"] for m in fixtures} | {m["away"]["id"] for m in fixtures}
        logger.info("Season %s: %d fixtures, %d finished", season_label(season), len(fixtures), len(season_finished))

    failures, missing = fetch_pages(client, "matches", finished, lambda i: f"match/{i}", _validate_match,
                                    out_dir, workers)
    team_failures, team_missing = fetch_pages(client, "teams", team_ids, lambda i: f"teams/{i}/overview/team",
                                              _validate_team, out_dir, workers, refresh=True)
    failures, missing = failures + team_failures, missing + team_missing

    rows, people = [], set()
    for match_id, season in finished.items():
        props = _read_cache(out_dir / "matches" / f"{match_id}.json.gz")
        if props is not None:
            rows.append(parse_match(props, season))
            people |= _lineup_people(props)
    if players:
        player_failures, player_missing = fetch_pages(client, "players", people, lambda i: f"players/{i}/player",
                                                      _validate_player, out_dir, workers)
        failures, missing = failures + player_failures, missing + player_missing

    matches = pd.DataFrame(rows).sort_values("kickoff_utc")
    out_dir.mkdir(parents=True, exist_ok=True)
    matches.to_csv(out_dir / "fotmob_matches.csv", index=False)
    # Source gaps (e.g. 111 of 380 2010/11 matches 404 on FotMob) are reported, not fatal.
    pd.DataFrame(missing, columns=["kind", "id", "error"]).to_csv(out_dir / "fotmob_missing.csv", index=False)
    if missing:
        logger.warning("%d pages missing on FotMob; see %s", len(missing), out_dir / "fotmob_missing.csv")
    (out_dir / "fotmob_failures.csv").unlink(missing_ok=True)  # drop a previous run's report
    if failures:
        pd.DataFrame(failures).to_csv(out_dir / "fotmob_failures.csv", index=False)
        raise IngestionError(f"{len(failures)} pages failed; see {out_dir / 'fotmob_failures.csv'}")
    return matches


def parse_unavailable(props: Dict, fetched_at: str) -> List[Dict]:
    general = props["general"]
    lineup = (props.get("content") or {}).get("lineup") or {}
    rows = []
    for side, key in (("home", "homeTeam"), ("away", "awayTeam")):
        team = lineup.get(key) or {}
        for p in team.get("unavailable") or []:
            u = p.get("unavailability") or {}
            rows.append({"match_id": int(general["matchId"]), "kickoff_utc": general["matchTimeUTCDate"],
                         "fetched_at_utc": fetched_at, "side": side, "team_id": team.get("id"),
                         "person_id": p.get("id"), "name": p.get("name"), "type": u.get("type"),
                         "injury_id": u.get("injuryId"), "expected_return": u.get("expectedReturn"),
                         "expected_return_date": u.get("expectedReturnDate")})
    return rows


def snapshot_upcoming(days_ahead: float = 3, client: Optional[FotmobClient] = None,
                      out_dir: Path = RAW_FOTMOB_DIR,
                      clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> pd.DataFrame:
    """Saves pages of league matches kicking off within days_ahead and appends their unavailable players."""
    client = client or FotmobClient()
    now = clock()
    fixtures = fetch_fixtures(client, LAST_SEASON, out_dir, refresh=True)
    upcoming = [m for m in fixtures if not m["status"].get("started") and not m["status"].get("cancelled")
                and now < datetime.fromisoformat(m["status"]["utcTime"].replace("Z", "+00:00"))
                <= now + timedelta(days=days_ahead)]
    rows = []
    for m in upcoming:  # at most a matchweek or two, so sequential
        fetched = clock()
        props = client.page_props(f"match/{m['id']}")
        general = props.get("general") or {}
        if str(general.get("matchId")) != m["id"]:
            raise IngestionError(f"match {m['id']}: page has match {general.get('matchId')}")
        if general.get("started"):
            logger.warning("match %s started before its snapshot; skipped", m["id"])
            continue
        stamp = fetched.strftime("%Y%m%dT%H%M%SZ")
        _write_cache(out_dir / "snapshots" / m["id"] / f"{stamp}.json.gz", props)
        rows += parse_unavailable(props, fetched.isoformat())
    frame = pd.DataFrame(rows, columns=["match_id", "kickoff_utc", "fetched_at_utc", "side", "team_id",
                                        "person_id", "name", "type", "injury_id", "expected_return",
                                        "expected_return_date"])
    path = out_dir / "fotmob_unavailable_snapshots.csv"
    frame.to_csv(path, mode="a", header=not path.exists(), index=False)
    logger.info("Snapshot: %d upcoming matches, %d unavailable players appended to %s",
                len(upcoming), len(frame), path)
    return frame


def snapshot_squads(client: Optional[FotmobClient] = None, out_dir: Path = RAW_FOTMOB_DIR):
    """Refresh only current league clubs and record immutable roster/health captures."""
    client = client or FotmobClient()
    fixtures = fetch_fixtures(client, LAST_SEASON, out_dir, refresh=True)
    teams = {m[side]["id"] for m in fixtures for side in ["home", "away"]}
    failures, missing = fetch_pages(client, "teams", teams, lambda i: f"teams/{i}/overview/team",
                                    _validate_team, out_dir, WORKERS, refresh=True)
    if failures or missing:
        raise IngestionError(f"Squad refresh incomplete: {len(failures)} failures, {len(missing)} missing teams")
    logger.info("Recorded dated squad captures for %d clubs", len(teams))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--squads" in sys.argv:
        snapshot_squads()
    elif "--snapshot" in sys.argv:
        snapshot_upcoming(float(args[0]) if args else 3)
    else:
        first = int(args[0]) if args else FIRST_SEASON
        last = int(args[1]) if len(args) > 1 else LAST_SEASON
        fetch_all(first, last, players="--players" in sys.argv)
