"""
src/data_collection/transfermarkt_fetcher.py
============================================
Resumable Transfermarkt scraper for point-in-time squad market values (EPL 2005/06 onward).

Inputs:  transfermarkt.co.uk season overview pages (clubs per season), squad pages (players per
         club-season) and, per player, the market-value-history and transfer-history JSON endpoints.
Outputs: raw responses cached under data/raw/transfermarkt/ (pages/, squads/, players/) and four
         parsed CSVs in the same folder:
           tm_club_seasons.csv   season, tm_club_id, club_name
           tm_squads.csv         season, tm_club_id, tm_player_id, player_name, position, date_of_birth
           tm_market_values.csv  tm_player_id, date, value_eur, club_name, tm_club_id
           tm_transfers.csv      tm_player_id, date, season, from/to club id + name, fee, upcoming

Design decisions:
  - Transfermarkt's T&C (section 11.1) forbid scraping and ML training on its content; the user
    decided on 2026-10-27 to scrape for educational use and accepts responsibility (projectmem).
  - The league club-value page only lists the current season's clubs, and squad pages show
    undated values, so squad value at a date is rebuilt from dated player values plus transfer
    spells (club at a date). This module only collects; it computes no features.
  - One sequential request at a time with a politeness pause; 429/5xx/network errors retried
    with exponential backoff + jitter (capped). A 403 or an unexpected page (possible bot check)
    raises BlockedError at once and is never cached: stop and ask the user, do not work around it.
  - Every validated response is cached, so re-running skips work already on disk. Delete a cache
    file to refetch it (current-season squads and player histories change over time).
  - Values come from the JSON 'y' field, which is euros; a non-euro label fails loudly.

Run: python -m src.data_collection.transfermarkt_fetcher [first_season] [last_season]
     e.g. python -m src.data_collection.transfermarkt_fetcher 2005 2026   (2005 = 2005/06)
"""

import json
import logging
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

import pandas as pd
import requests
from bs4 import BeautifulSoup

from src.utils.config import RAW_DIR

logger = logging.getLogger(__name__)

BASE_URL = "https://www.transfermarkt.co.uk"
RAW_TM_DIR = RAW_DIR / "transfermarkt"
FIRST_SEASON = 2005
LAST_SEASON = 2026
USER_AGENT = "football_pred research scraper (educational, non-commercial)"
REQUEST_TIMEOUT_SECONDS = 30
REQUEST_PAUSE_SECONDS = 2.0  # politeness rate limit toward Transfermarkt
PAUSE_JITTER_SECONDS = 1.0
MAX_RETRIES = 4
BACKOFF_BASE_SECONDS = 5.0
BACKOFF_CAP_SECONDS = 120.0
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

CLUB_ID_RE = re.compile(r"/verein/(\d+)")
PLAYER_ID_RE = re.compile(r"/spieler/(\d+)")
CREST_ID_RE = re.compile(r"/wappen/[^/]+/(\d+)[._]")
DMY_RE = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


class IngestionError(RuntimeError):
    """Raised when one or more Transfermarkt resources could not be fetched or parsed."""


class BlockedError(IngestionError):
    """Raised on a 403 or an unexpected page: possible bot check, stop and ask the user."""


def _dmy_to_iso(text: str) -> Optional[str]:
    match = DMY_RE.search(text or "")
    if not match:
        return None
    day, month, year = match.groups()
    return datetime(int(year), int(month), int(day)).date().isoformat()


def _id_from(pattern: re.Pattern, text: Optional[str]) -> Optional[int]:
    match = pattern.search(text or "")
    return int(match.group(1)) if match else None


def _items_table(html: str):
    table = BeautifulSoup(html, "lxml").select_one("table.items")
    if table is None:
        raise ValueError("no table.items in page")
    return table


def is_items_page(text: str) -> bool:
    return 'class="items"' in text


def is_json_with(key: str) -> Callable[[str], bool]:
    def check(text: str) -> bool:
        try:
            return key in json.loads(text)
        except ValueError:
            return False
    return check


def parse_season_page(html: str, season: int) -> List[Dict]:
    """Clubs of one league season with the squad-page path for each."""
    rows = []
    for tr in _items_table(html).select("tbody > tr"):
        name_link = tr.select_one("td.hauptlink a[href*='/verein/']")
        squad_link = tr.select_one("a[href*='/kader/verein/']")
        if name_link is None or squad_link is None:
            continue
        rows.append({
            "season": season,
            "tm_club_id": _id_from(CLUB_ID_RE, name_link["href"]),
            "club_name": name_link.get_text(strip=True),
            "squad_path": squad_link["href"],
        })
    if len(rows) != 20:
        raise ValueError(f"season {season}: expected 20 clubs, parsed {len(rows)}")
    return rows


def parse_squad_page(html: str, season: int, tm_club_id: int) -> List[Dict]:
    """Every player registered to the club in that season (detailed squad view)."""
    rows = []
    for tr in _items_table(html).select("tbody > tr"):
        link = tr.select_one("td.hauptlink a[href*='/profil/spieler/']")
        if link is None:
            continue
        cells = tr.find_all("td", recursive=False)
        inline_rows = tr.select("table.inline-table tr")
        position = inline_rows[1].get_text(strip=True) if len(inline_rows) > 1 else None
        rows.append({
            "season": season,
            "tm_club_id": tm_club_id,
            "tm_player_id": _id_from(PLAYER_ID_RE, link["href"]),
            "player_name": link.get_text(strip=True),
            "position": position,
            "date_of_birth": _dmy_to_iso(cells[2].get_text(" ", strip=True)) if len(cells) > 2 else None,
        })
    if not rows:
        raise ValueError(f"club {tm_club_id} season {season}: no players parsed")
    return rows


def parse_market_values(text: str, tm_player_id: int) -> List[Dict]:
    """Dated market values in euros; '-' points (no value, e.g. retired) are skipped."""
    rows = []
    for point in json.loads(text)["list"]:
        label = point.get("mw") or ""
        if label == "-":
            continue
        if not label.startswith("€"):
            raise ValueError(f"player {tm_player_id}: non-euro market value label {label!r}")
        rows.append({
            "tm_player_id": tm_player_id,
            "date": _dmy_to_iso(point["datum_mw"]),
            "value_eur": int(point["y"]),
            "club_name": point.get("verein"),
            "tm_club_id": _id_from(CREST_ID_RE, point.get("wappen")),
        })
    return rows


def parse_transfers(text: str, tm_player_id: int) -> List[Dict]:
    """Transfer history including loans and loan returns (fee text kept verbatim)."""
    rows = []
    for item in json.loads(text)["transfers"]:
        rows.append({
            "tm_player_id": tm_player_id,
            "date": item.get("dateUnformatted") or _dmy_to_iso(item.get("date", "")),
            "season": item.get("season"),
            "from_club_id": _id_from(CLUB_ID_RE, item["from"].get("href")),
            "from_club_name": item["from"].get("clubName"),
            "to_club_id": _id_from(CLUB_ID_RE, item["to"].get("href")),
            "to_club_name": item["to"].get("clubName"),
            "fee": item.get("fee"),
            "upcoming": bool(item.get("upcoming") or item.get("futureTransfer")),
        })
    return rows


class CachedFetcher:
    """Sequential, rate-limited GET with an on-disk cache of validated responses."""

    def __init__(self, cache_dir: Path = RAW_TM_DIR, session: Optional[requests.Session] = None,
                 pause_seconds: float = REQUEST_PAUSE_SECONDS, sleep: Callable[[float], None] = time.sleep):
        self.cache_dir = Path(cache_dir)
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", USER_AGENT)
        self.pause_seconds = pause_seconds
        self.sleep = sleep
        self.network_requests = 0

    def get(self, path: str, cache_name: str, is_valid: Callable[[str], bool]) -> str:
        cached = self.cache_dir / cache_name
        if cached.exists():
            return cached.read_text(encoding="utf-8")
        text = self._download(path)
        if not is_valid(text):
            raise BlockedError(f"unexpected response for {path} (possible bot check); not cached")
        cached.parent.mkdir(parents=True, exist_ok=True)
        tmp = cached.with_name(cached.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(cached)
        return text

    def _download(self, path: str) -> str:
        last_error: Optional[str] = None
        for attempt in range(MAX_RETRIES):
            if self.network_requests:
                self.sleep(self.pause_seconds + random.uniform(0, PAUSE_JITTER_SECONDS))  # rate limit
            self.network_requests += 1
            try:
                res = self.session.get(BASE_URL + path, timeout=REQUEST_TIMEOUT_SECONDS)
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_error = repr(exc)
            else:
                if res.status_code == 200:
                    res.encoding = "utf-8"
                    return res.text
                if res.status_code == 403:
                    raise BlockedError(f"403 for {path}: possible bot check, stop and ask the user")
                if res.status_code not in RETRYABLE_STATUS:
                    raise IngestionError(f"HTTP {res.status_code} for {path}")
                last_error = f"HTTP {res.status_code}"
                retry_after = res.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    self.sleep(min(float(retry_after), BACKOFF_CAP_SECONDS))  # server-requested backoff
                    continue
            delay = min(BACKOFF_CAP_SECONDS, BACKOFF_BASE_SECONDS * 2 ** attempt) * random.uniform(0.5, 1.0)
            logger.warning("Transfermarkt %s failed (%s); retry %d in %.0fs", path, last_error, attempt + 1, delay)
            self.sleep(delay)  # retry backoff
        raise IngestionError(f"{path} failed after {MAX_RETRIES} attempts: {last_error}")


def fetch_all(first_season: int = FIRST_SEASON, last_season: int = LAST_SEASON,
              fetcher: Optional[CachedFetcher] = None, out_dir: Path = RAW_TM_DIR) -> Dict[str, pd.DataFrame]:
    """Fetches clubs, squads and player histories for the seasons and writes the parsed CSVs."""
    fetcher = fetcher or CachedFetcher(cache_dir=out_dir)
    clubs, squads, values, transfers, failures = [], [], [], [], []

    for season in range(first_season, last_season + 1):
        html = fetcher.get(f"/premier-league/startseite/wettbewerb/GB1/plus/?saison_id={season}",
                           f"pages/season_{season}.html", is_items_page)
        season_clubs = parse_season_page(html, season)
        clubs.extend(season_clubs)
        for club in season_clubs:
            squad_html = fetcher.get(f"{club['squad_path']}/plus/1",
                                     f"squads/kader_{club['tm_club_id']}_{season}.html", is_items_page)
            squads.extend(parse_squad_page(squad_html, season, club["tm_club_id"]))
        logger.info("Season %d: %d clubs, %d squad rows so far", season, len(season_clubs), len(squads))

    player_ids = sorted({row["tm_player_id"] for row in squads})
    logger.info("%d unique players across %d squad rows", len(player_ids), len(squads))
    for i, player_id in enumerate(player_ids, 1):
        try:
            mv = fetcher.get(f"/ceapi/marketValueDevelopment/graph/{player_id}",
                             f"players/mv_{player_id}.json", is_json_with("list"))
            values.extend(parse_market_values(mv, player_id))
            th = fetcher.get(f"/ceapi/transferHistory/list/{player_id}",
                             f"players/th_{player_id}.json", is_json_with("transfers"))
            transfers.extend(parse_transfers(th, player_id))
        except BlockedError:
            raise
        except (IngestionError, ValueError, KeyError) as exc:
            failures.append({"tm_player_id": player_id, "error": str(exc)})
        if i % 250 == 0:
            logger.info("Players %d/%d (network requests %d, failures %d)",
                        i, len(player_ids), fetcher.network_requests, len(failures))

    frames = {
        "tm_club_seasons": pd.DataFrame(clubs).drop(columns="squad_path"),
        "tm_squads": pd.DataFrame(squads).drop_duplicates(["season", "tm_club_id", "tm_player_id"]),
        "tm_market_values": pd.DataFrame(values).drop_duplicates().sort_values(["tm_player_id", "date"]),
        "tm_transfers": pd.DataFrame(transfers).drop_duplicates().sort_values(["tm_player_id", "date"]),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        frame.to_csv(out_dir / f"{name}.csv", index=False)
    if failures:
        pd.DataFrame(failures).to_csv(out_dir / "tm_failures.csv", index=False)
        raise IngestionError(f"{len(failures)} players failed; see {out_dir / 'tm_failures.csv'}")
    return frames


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    first = int(sys.argv[1]) if len(sys.argv) > 1 else FIRST_SEASON
    last = int(sys.argv[2]) if len(sys.argv) > 2 else LAST_SEASON
    fetch_all(first, last)
