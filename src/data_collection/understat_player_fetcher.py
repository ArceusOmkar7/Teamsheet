"""
src/data_collection/understat_player_fetcher.py
================================================
Resumable per-match Understat player-log scraper (via soccerdata) that never fails silently.

Inputs:  Understat schedule for the requested seasons (e.g. "2526", "2627").
Outputs: append-only CSV in the same column layout as understat_player_match_logs_raw.csv,
         written to its OWN file so freshly scraped data is never mixed into the historical raw file
         until it has been validated and merged in a separate step.

Design decisions:
  - One request per match, persisted immediately; re-running skips game_ids already on disk.
  - Transient errors retried with exponential backoff + jitter (capped); permanent failures are
    collected and raised as IngestionError at the end (the old pipeline printed a "Notice" and moved on).
  - A fixed inter-request pause is a politeness rate limit toward Understat, not a wait-for-completion guess.
  - Each match is validated (rows per team) and anomalies are reported, not dropped.

Run: python -m src.data_collection.understat_player_fetcher 2526 2627
"""

import logging
import random
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

import pandas as pd
import numpy as np

from src.utils.config import RAW_STATS_DIR

logger = logging.getLogger(__name__)

TARGET_LEAGUE = "ENG-Premier League"
DEFAULT_OUT_PATH = RAW_STATS_DIR / "understat_player_match_logs_new_raw.csv"
REQUEST_PAUSE_SECONDS = 1.0  # politeness rate limit toward Understat
MAX_RETRIES = 4
BACKOFF_BASE_SECONDS = 2.0
BACKOFF_CAP_SECONDS = 60.0
MIN_ROWS_PER_TEAM = 11  # a team always fields 11 players
MAX_ROWS_PER_TEAM = 23


class IngestionError(RuntimeError):
    """Raised when one or more matches could not be fetched."""


def validate_match_rows(df: pd.DataFrame) -> List[str]:
    """Returns human-readable problems for one match's player rows (empty list = fine)."""
    problems = []
    stat_fields = ["minutes", "goals", "assists", "shots", "xg", "xa", "key_passes"]
    required = {"game_id", "player_id", "team_id", "position", *stat_fields}
    if not required.issubset(df.columns):
        return [f"missing columns: {sorted(required - set(df.columns))}"]
    if df.empty or df.game_id.nunique() != 1:
        problems.append("expected exactly one nonempty match")
    if df[list(required)].isna().any().any():
        problems.append("null player identity or minutes")
    stats = df[stat_fields].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(stats).all() or (stats < 0).any():
        problems.append("missing/invalid sourced performance statistics")
    if df.duplicated(["game_id", "player_id"]).any():
        problems.append("duplicate player rows")
    minutes = pd.to_numeric(df.minutes, errors="coerce")
    if not np.isfinite(minutes).all() or not minutes.between(0, 130).all():
        problems.append("invalid minutes")
    per_team = df.groupby("team_id").size()
    if len(per_team) != 2:
        problems.append(f"expected 2 teams, found {len(per_team)}")
    for team_id, n in per_team.items():
        if not MIN_ROWS_PER_TEAM <= n <= MAX_ROWS_PER_TEAM:
            problems.append(f"team {team_id} has {n} rows")
    return problems


def _fetch_with_retries(fetch: Callable[[int], pd.DataFrame], game_id: int) -> pd.DataFrame:
    last_error: Optional[Exception] = None
    for attempt in range(MAX_RETRIES):
        try:
            return fetch(game_id)
        except Exception as e:  # network/parse errors from the scraper are heterogeneous
            last_error = e
            delay = min(BACKOFF_CAP_SECONDS, BACKOFF_BASE_SECONDS * (2 ** attempt)) * (0.5 + random.random())
            logger.warning("game %s attempt %d/%d failed: %s (retry in %.1fs)", game_id, attempt + 1, MAX_RETRIES, e, delay)
            time.sleep(delay)  # retry backoff
    raise IngestionError(f"game {game_id} failed after {MAX_RETRIES} attempts: {last_error}")


def fetch_player_logs(
    seasons: List[str],
    out_path: Path = DEFAULT_OUT_PATH,
    understat=None,
    pause: float = REQUEST_PAUSE_SECONDS,
) -> Dict[str, object]:
    """
    Scrapes player match logs for every finished match in `seasons` that is not yet in `out_path`.
    `understat` is injectable for tests; defaults to soccerdata.Understat.
    Raises IngestionError listing every failed game after attempting all of them.
    """
    if understat is None:
        import soccerdata as sd
        understat = sd.Understat(leagues=TARGET_LEAGUE, seasons=seasons)

    schedule = understat.read_schedule(include_matches_without_data=False).reset_index()
    wanted = schedule["game_id"].astype(int).tolist()

    done = set()
    if out_path.exists():
        existing = pd.read_csv(out_path)
        invalid = [game for game, rows in existing.groupby("game_id") if validate_match_rows(rows)]
        if invalid:
            raise IngestionError(f"Existing staging file contains invalid matches: {invalid}")
        done = set(existing.game_id.astype(int))
    todo = [g for g in wanted if g not in done]
    logger.info("%d matches scheduled with data, %d already on disk, %d to fetch", len(wanted), len(done), len(todo))

    failed: Dict[int, str] = {}
    anomalies: Dict[int, List[str]] = {}
    out_path.parent.mkdir(parents=True, exist_ok=True)

    for i, game_id in enumerate(todo, 1):
        try:
            df = _fetch_with_retries(lambda g: understat.read_player_match_stats(match_id=g), game_id).reset_index()
        except IngestionError as e:
            failed[game_id] = str(e)
            continue
        problems = validate_match_rows(df)
        if problems:
            anomalies[game_id] = problems
            failed[game_id] = "; ".join(problems)
            continue
        if set(df.game_id.astype(int)) != {game_id}:
            failed[game_id] = "source returned a different game_id"
            continue
        df.to_csv(out_path, mode="a", header=not out_path.exists(), index=False)
        if i % 25 == 0:
            logger.info("fetched %d/%d", i, len(todo))
        time.sleep(pause)

    summary = {"requested": len(todo), "failed": failed, "anomalies": anomalies, "out_path": str(out_path)}
    if failed:
        raise IngestionError(f"{len(failed)} of {len(todo)} matches failed: {sorted(failed)}")
    return summary


def merge_into_raw(
    new_path: Path = DEFAULT_OUT_PATH,
    raw_path: Path = RAW_STATS_DIR / "understat_player_match_logs_raw.csv",
) -> int:
    """Appends validated new logs to the combined raw file (dedupe on game_id+player_id). Returns rows added."""
    if not new_path.exists():
        return 0
    new = pd.read_csv(new_path)
    invalid = {str(game): validate_match_rows(rows) for game, rows in new.groupby("game_id")}
    invalid = {game: problems for game, problems in invalid.items() if problems}
    if invalid:
        raise IngestionError(f"Refusing to merge invalid player logs: {invalid}")
    old = pd.read_csv(raw_path) if raw_path.exists() else new.iloc[0:0]  # fresh setup: no combined file yet
    combined = pd.concat([old, new], ignore_index=True).drop_duplicates(subset=["game_id", "player_id"], keep="last")
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = raw_path.with_suffix(".csv.tmp")
    combined.to_csv(temporary, index=False)
    temporary.replace(raw_path)
    return len(combined) - len(old)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    seasons_arg = sys.argv[1:] or ["2526", "2627"]
    result = fetch_player_logs(seasons_arg)
    print(f"Fetched {result['requested']} matches -> {result['out_path']}")
    if result["anomalies"]:
        print(f"Anomalies in {len(result['anomalies'])} matches: {result['anomalies']}")
