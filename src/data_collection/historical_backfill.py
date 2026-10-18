"""Backfill verified EPL results/odds and Understat team xG for Phase B.

Inputs: Football-Data season CSVs, soccerdata Understat schedules, existing raw files.
Outputs: data/phase_b/history.csv and provenance.json; production data is untouched.
Decisions: exact team aliases only; reject duplicate keys, score mismatches, incomplete
completed seasons, and invalid odds. Missing xG/odds remain NaN, never zero-filled.
Run: python -m src.data_collection.historical_backfill [--offline]
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from src.preprocessing.entity_resolver import TEAM_NAME_MAP
from src.utils.config import DATA_DIR, RAW_FOOTBALL_DATA_DIR, RAW_STATS_DIR

OUT_DIR = DATA_DIR / "phase_b"
HISTORICAL_ALIASES = {
    "Birmingham": "BIR", "Blackburn": "BLB", "Bolton": "BOL",
    "Charlton": "CHA", "Derby": "DER", "Blackpool": "BPL", "Middlesbrough": "MID",
    "Portsmouth": "POR", "Reading": "REA", "Stoke": "STO",
    "Swansea": "SWA", "Wigan": "WIG", "QPR": "QPR", "Cardiff": "CAR",
    "Huddersfield": "HUD", "Queens Park Rangers": "QPR",
}
ODDS = ["B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
        "AvgH", "AvgD", "AvgA", "AvgCH", "AvgCD", "AvgCA"]
KEY = ["season", "home_team_id", "away_team_id"]


def team_id(name):
    """Resolve documented provider names exactly, never by fuzzy similarity."""
    aliases = TEAM_NAME_MAP | HISTORICAL_ALIASES
    if name not in aliases:
        raise ValueError(f"Unmapped historical team: {name!r}")
    return aliases[name]


def normalize_results(raw, year):
    """Validate a completed 20-club season and retain only sourced columns."""
    raw = raw.dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="all").copy()
    if raw[["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]].isna().any().any():
        raise ValueError(f"{year}: incomplete fixture/result")
    df = pd.DataFrame({
        "date": pd.to_datetime(raw.Date, dayfirst=True, format="mixed", errors="raise").dt.normalize(),
        "home_team_id": raw.HomeTeam.map(team_id), "away_team_id": raw.AwayTeam.map(team_id),
        "home_goals": pd.to_numeric(raw.FTHG, errors="raise"),
        "away_goals": pd.to_numeric(raw.FTAG, errors="raise"), "result_label": raw.FTR,
    })
    df["season"] = f"{year}-{year + 1}"
    df["match_id"] = str(year) + "_" + df.home_team_id + "_VS_" + df.away_team_id
    goals = df[["home_goals", "away_goals"]].to_numpy()
    if not np.isfinite(goals).all() or (goals < 0).any() or (goals != np.floor(goals)).any():
        raise ValueError(f"{year}: invalid goals")
    expected = np.where(goals[:, 0] > goals[:, 1], "H", np.where(goals[:, 0] == goals[:, 1], "D", "A"))
    if not np.array_equal(expected, df.result_label):
        raise ValueError(f"{year}: result labels disagree with goals")
    clubs = set(df.home_team_id) | set(df.away_team_id)
    if len(df) != 380 or len(clubs) != 20 or df.duplicated(KEY).any():
        raise ValueError(f"{year}: expected 380 unique directed fixtures / 20 clubs; got {len(df)} / {len(clubs)}")
    if (df.home_team_id == df.away_team_id).any() or not df.groupby("home_team_id").size().eq(19).all():
        raise ValueError(f"{year}: invalid round-robin schedule")
    # Calendar-year parsing with two-digit years is checked against the claimed season.
    if not df.date.between(f"{year}-07-01", f"{year + 1}-08-01").all():
        raise ValueError(f"{year}: dates outside season")
    for col in ODDS:
        df[col] = pd.to_numeric(raw[col], errors="raise") if col in raw else np.nan
        observed = df[col].dropna()
        if not np.isfinite(observed).all() or (observed <= 1).any():
            raise ValueError(f"{year}: invalid decimal odds in {col}")
    return df


def merge_xg(results, schedules):
    """Require score agreement; quarantine date disagreements without altering source dates."""
    xg = schedules.copy()
    xg = xg[xg.is_result.astype(str).str.lower().eq("true")].copy()
    xg["season"] = xg.season_id.map(lambda y: f"{int(y)}-{int(y) + 1}")
    xg["home_team_id"] = xg.home_team.map(team_id)
    xg["away_team_id"] = xg.away_team.map(team_id)
    xg["date"] = pd.to_datetime(xg.date, format="mixed").dt.normalize()
    cols = KEY + ["date", "home_goals", "away_goals", "home_xg", "away_xg"]
    joined = results.merge(xg[cols], on=KEY, how="left", suffixes=("", "_understat"), validate="one_to_one")
    present = joined.date_understat.notna()
    for col in ["home_goals", "away_goals"]:
        bad = present & joined[col].ne(joined[col + "_understat"])
        if bad.any():
            raise ValueError(f"Understat {col} mismatch: {joined.loc[bad, 'match_id'].tolist()[:5]}")
    values = joined.loc[present, ["home_xg", "away_xg"]].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Understat completed matches contain missing/invalid xG")
    bad_date = present & joined.date.ne(joined.date_understat)
    joined["xg_rejection_reason"] = np.where(bad_date, "provider_date_disagreement", "")
    joined.loc[bad_date, ["home_xg", "away_xg"]] = np.nan
    return joined.drop(columns=["home_goals_understat", "away_goals_understat"])


def source_record(path, url, downloaded=False):
    return {"file": str(path.relative_to(DATA_DIR)), "source_url": url,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "downloaded_this_run": downloaded,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat() if downloaded else None}


def run(offline=False, start_year=2005, end_year=2025):
    """Fetch/cache and validate; publish history only after every check succeeds."""
    root = OUT_DIR / "raw"
    root.mkdir(parents=True, exist_ok=True)
    provenance, frames = [], []
    for year in range(start_year, end_year + 1):
        code = f"{year % 100:02d}{(year + 1) % 100:02d}"
        url = f"https://football-data.co.uk/mmz4281/{code}/E0.csv"
        old = RAW_FOOTBALL_DATA_DIR / f"E0_{code}.csv"
        path = old if old.exists() else root / f"E0_{code}.csv"
        downloaded = False
        if not path.exists():
            if offline:
                raise FileNotFoundError(f"Offline: missing {path}")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            # Validate before caching, so an HTML error page never becomes a season file.
            from io import BytesIO
            normalize_results(pd.read_csv(BytesIO(response.content), encoding="utf-8-sig"), year)
            path.write_bytes(response.content)
            downloaded = True
        frame = normalize_results(pd.read_csv(path, encoding="utf-8-sig"), year)
        frames.append(frame)
        provenance.append(source_record(path, url, downloaded))
        print(f"Results {year}/{year + 1}: {len(frame)} validated", flush=True)
    schedules = []
    # Fetch only the history not already present in the production raw schedule.
    current = RAW_STATS_DIR / "understat_matches_raw.csv"
    covered = set()
    if current.exists():
        current_df = pd.read_csv(current)
        schedules.append(current_df)
        covered = set(pd.to_numeric(current_df.season_id).astype(int))
        provenance.append(source_record(current, "https://understat.com/league/EPL"))
    for year in range(max(2014, start_year), end_year + 1):
        if year in covered:
            continue
        path = root / f"understat_schedule_{year}.csv"
        downloaded = False
        if not path.exists():
            if offline:
                raise FileNotFoundError(f"Offline: missing {path}")
            os.environ.setdefault("SOCCERDATA_DIR", str(root / "soccerdata"))
            import soccerdata as sd
            reader = sd.Understat(leagues="ENG-Premier League", seasons=[f"{year}-{year + 1}"],
                                  data_dir=root / "soccerdata" / "understat")
            frame = reader.read_schedule().reset_index()
            frame.to_csv(path, index=False)
            downloaded = True
        frame = pd.read_csv(path)
        schedules.append(frame)
        provenance.append(source_record(path, f"https://understat.com/league/EPL/{year}", downloaded))
        print(f"Understat {year}/{year + 1}: {len(frame)} rows", flush=True)
    joined = merge_xg(pd.concat(frames, ignore_index=True), pd.concat(schedules, ignore_index=True))
    coverage = []
    for season, frame in joined.groupby("season"):
        xg_n = int(frame[["home_xg", "away_xg"]].notna().all(axis=1).sum())
        if int(season[:4]) >= 2014 and frame.date_understat.notna().sum() != len(frame):
            raise ValueError(f"{season}: Understat fixture coverage incomplete")
        coverage.append({"season": season, "matches": len(frame), "xg_matches": xg_n,
                         "xg_date_rejections": int(frame.xg_rejection_reason.ne("").sum()),
                         "bet365_preclosing_matches": int(frame[["B365H", "B365D", "B365A"]].notna().all(axis=1).sum())})
    joined = joined.sort_values(["date", "match_id"]).reset_index(drop=True)
    joined.to_csv(OUT_DIR / "history.csv", index=False, date_format="%Y-%m-%d")
    joined.loc[joined.xg_rejection_reason.ne("")].to_csv(OUT_DIR / "rejected_xg.csv", index=False)
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "sources": provenance,
              "coverage": coverage, "history_sha256": hashlib.sha256((OUT_DIR / "history.csv").read_bytes()).hexdigest(),
              "policy": "No imputation of observed data; pre-2014 and date-disputed xG are missing. Original Understat dates retained. Cached source retrieval times unknown (null)."}
    (OUT_DIR / "provenance.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {len(joined)} verified matches to {OUT_DIR / 'history.csv'}", flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    run(offline=args.offline)
