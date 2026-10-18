"""Capture immutable live EPL source snapshots and cross-check result identities.

Inputs: Football-Data results/upcoming odds, Understat schedule, official FPL fixtures/teams.
Outputs: timestamped data/live_evaluation/snapshots and validated live results/fixtures.
Decisions: exact aliases and real kickoff timestamps only; source lag and missing odds
remain explicit. Understat-only results may supply past context, with provenance.
Run: imported by python -m src.pipeline.live_evaluation
"""

from datetime import datetime, timezone
from io import BytesIO
import hashlib
import json
import os
from pathlib import Path
import uuid

import numpy as np
import pandas as pd
import requests

from src.data_collection.historical_backfill import team_id
from src.utils.config import DATA_DIR

LIVE_DIR = DATA_DIR / "live_evaluation"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture_sources(year=2026):
    now = datetime.now(timezone.utc)
    snapshot = LIVE_DIR / "snapshots" / (now.strftime("%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8])
    snapshot.mkdir(parents=True)
    sources, errors = {}, {}

    def get(name, url, optional=False):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            path = snapshot / name
            path.write_bytes(response.content)
            sources[name] = {"url": url, "sha256": digest(path),
                             "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                             "last_modified": response.headers.get("Last-Modified")}
            return response
        except (requests.RequestException, OSError) as exc:
            errors[name] = str(exc)
            if not optional:
                raise
            return None

    code = f"{year % 100:02d}{(year + 1) % 100:02d}"
    get("football_results.csv", f"https://football-data.co.uk/mmz4281/{code}/E0.csv")
    get("fpl_fixtures.json", "https://fantasy.premierleague.com/api/fixtures/")
    get("fpl_bootstrap.json", "https://fantasy.premierleague.com/api/bootstrap-static/")
    get("upcoming_odds.csv", "https://football-data.co.uk/fixtures.csv", optional=True)
    os.environ.setdefault("SOCCERDATA_DIR", str(LIVE_DIR / "soccerdata"))
    import soccerdata as sd
    reader = sd.Understat(leagues="ENG-Premier League", seasons=[f"{year}-{year + 1}"], no_cache=True,
                          data_dir=LIVE_DIR / "soccerdata" / "understat")
    schedule = reader.read_schedule().reset_index()
    schedule.to_csv(snapshot / "understat_schedule.csv", index=False)
    sources["understat_schedule.csv"] = {"url": f"https://understat.com/league/EPL/{year}",
                                        "sha256": digest(snapshot / "understat_schedule.csv"),
                                        "retrieved_at_utc": datetime.now(timezone.utc).isoformat()}
    manifest = {"year": year, "captured_at_utc": datetime.now(timezone.utc).isoformat(),
                "sources": sources, "optional_source_errors": errors}
    (snapshot / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return snapshot


def normalize_fixtures(fixtures, bootstrap, year):
    teams = {int(t["id"]): team_id(t["name"]) for t in bootstrap["teams"]}
    rows = []
    for fixture in fixtures:
        home, away = teams[int(fixture["team_h"])], teams[int(fixture["team_a"])]
        kickoff = pd.to_datetime(fixture["kickoff_time"], utc=True) if fixture.get("kickoff_time") else pd.NaT
        if pd.notna(kickoff) and not pd.Timestamp(f"{year}-07-01", tz="UTC") <= kickoff < pd.Timestamp(f"{year + 1}-08-01", tz="UTC"):
            raise ValueError("FPL fixture lies outside the requested season")
        rows.append({"match_id": f"{year}_{home}_VS_{away}", "fpl_id": int(fixture["id"]),
                     "home_team_id": home, "away_team_id": away, "kickoff_utc": kickoff,
                     "fpl_finished": bool(fixture["finished"]),
                     "fpl_home_goals": fixture.get("team_h_score"), "fpl_away_goals": fixture.get("team_a_score")})
    frame = pd.DataFrame(rows).set_index("match_id")
    if frame.index.duplicated().any() or len(frame) != 380:
        raise ValueError("FPL must provide 380 unique directed EPL fixtures")
    return frame


def normalize_live_results(raw, year):
    raw = raw.dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="all").copy()
    required = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]
    if raw.empty or raw[required].isna().any().any():
        raise ValueError("Missing result identity or score in live Football-Data feed")
    frame = pd.DataFrame({"date": pd.to_datetime(raw.Date, dayfirst=True, format="mixed").dt.normalize(),
                          "home_team_id": raw.HomeTeam.map(team_id), "away_team_id": raw.AwayTeam.map(team_id),
                          "home_goals": pd.to_numeric(raw.FTHG), "away_goals": pd.to_numeric(raw.FTAG)})
    frame["match_id"] = str(year) + "_" + frame.home_team_id + "_VS_" + frame.away_team_id
    goals = frame[["home_goals", "away_goals"]].to_numpy(float)
    if not np.isfinite(goals).all() or (goals < 0).any() or (goals != np.floor(goals)).any():
        raise ValueError("Invalid live Football-Data scores")
    labels = np.where(goals[:, 0] > goals[:, 1], "H", np.where(goals[:, 0] == goals[:, 1], "D", "A"))
    if not np.array_equal(labels, raw.FTR) or frame.match_id.duplicated().any():
        raise ValueError("Conflicting live result labels or duplicate fixtures")
    return frame.set_index("match_id")


def load_snapshot(snapshot):
    snapshot = Path(snapshot)
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    for name, source in manifest["sources"].items():
        if digest(snapshot / name) != source["sha256"]:
            raise ValueError(f"Source hash changed: {name}")
    year = manifest["year"]
    fixtures = normalize_fixtures(json.loads((snapshot / "fpl_fixtures.json").read_text(encoding="utf-8")),
                                  json.loads((snapshot / "fpl_bootstrap.json").read_text(encoding="utf-8")), year)
    football = normalize_live_results(pd.read_csv(snapshot / "football_results.csv"), year)
    schedule = pd.read_csv(snapshot / "understat_schedule.csv")
    completed = schedule[schedule.is_result.astype(str).str.lower().eq("true")].copy()
    if not completed.has_data.astype(str).str.lower().eq("true").all():
        raise ValueError("Completed current-season matches lack Understat xG data")
    completed["match_id"] = str(year) + "_" + completed.home_team.map(team_id) + "_VS_" + completed.away_team.map(team_id)
    if completed.match_id.duplicated().any() or not completed.season_id.eq(year).all():
        raise ValueError("Invalid Understat fixture IDs or season")
    understat = completed.set_index("match_id")
    if not set(football.index).issubset(understat.index):
        raise ValueError("Completed Football-Data results lack Understat coverage; cannot forecast")
    if not set(fixtures.index[fixtures.fpl_finished]).issubset(understat.index):
        raise ValueError("Completed FPL fixtures lack Understat coverage; cannot forecast")
    rows = []
    for match_id, row in understat.iterrows():
        fixture = fixtures.loc[match_id]
        if pd.isna(fixture.kickoff_utc):
            raise ValueError(f"Missing sourced kickoff for completed result: {match_id}")
        date = fixture.kickoff_utc.tz_convert("Europe/London").tz_localize(None).normalize()
        if pd.to_datetime(row.date).normalize() != date:
            raise ValueError(f"Understat/FPL date disagreement: {match_id}")
        values = np.asarray([row.home_goals, row.away_goals, row.home_xg, row.away_xg], dtype=float)
        if not np.isfinite(values).all() or (values < 0).any() or not values[:2].tolist() == np.floor(values[:2]).tolist():
            raise ValueError(f"Invalid/missing Understat score or xG: {match_id}")
        in_football = match_id in football.index
        if in_football:
            other = football.loc[match_id]
            if other.date != date or [other.home_goals, other.away_goals] != values[:2].tolist():
                raise ValueError(f"Football-Data/Understat score/date disagreement: {match_id}")
        fpl_confirmed = bool(fixture.fpl_finished)
        if fpl_confirmed and [fixture.fpl_home_goals, fixture.fpl_away_goals] != values[:2].tolist():
            raise ValueError(f"FPL/Understat score disagreement: {match_id}")
        rows.append({"match_id": match_id, "season": f"{year}-{year + 1}", "date": date,
                     "home_team_id": fixture.home_team_id, "away_team_id": fixture.away_team_id,
                     "home_goals": values[0], "away_goals": values[1], "home_xg": values[2], "away_xg": values[3],
                     "result_source": "Football-Data + Understat" if in_football else "Understat",
                     "settlement_confirmed": in_football or fpl_confirmed})
    results = pd.DataFrame(rows)
    if results.empty:
        raise ValueError("No current-season xG/result observations available")
    coverage = {"football_data_results": len(football), "understat_results_with_xg": len(results),
                "understat_only_results": int(results.result_source.eq("Understat").sum()),
                "settlement_confirmed_results": int(results.settlement_confirmed.sum()),
                "fpl_fixtures": len(fixtures), "missing_kickoff_fixtures": int(fixtures.kickoff_utc.isna().sum())}
    return manifest, fixtures, results, coverage


def upcoming_market(snapshot, fixtures):
    """Only real complete odds matched to the sourced fixture date; otherwise no benchmark."""
    path = Path(snapshot) / "upcoming_odds.csv"
    if not path.exists():
        return {}
    raw = pd.read_csv(path)
    if not {"Div", "Date", "HomeTeam", "AwayTeam", "B365H", "B365D", "B365A"}.issubset(raw.columns):
        return {}
    out = {}
    for row in raw[raw.Div.eq("E0")].itertuples():
        date = pd.to_datetime(row.Date, dayfirst=True)
        year = date.year if date.month >= 7 else date.year - 1
        match_id = f"{year}_{team_id(row.HomeTeam)}_VS_{team_id(row.AwayTeam)}"
        if match_id not in fixtures.index or pd.isna(fixtures.loc[match_id, "kickoff_utc"]):
            continue
        fixture_date = fixtures.loc[match_id, "kickoff_utc"].tz_convert("Europe/London").date()
        odds = np.array([row.B365H, row.B365D, row.B365A], dtype=float)
        if date.date() != fixture_date or not np.isfinite(odds).all() or not (odds > 1).all():
            continue
        inv = 1 / odds
        out[match_id] = (inv / inv.sum()).tolist()
    return out
