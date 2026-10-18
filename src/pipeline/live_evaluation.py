"""Capture first pre-kickoff forecasts and score them only after verified results.

Inputs: frozen Phase B selection, historical xG, immutable live source snapshots.
Outputs: append-only SQLite ledger, fixed protocol, fitted-state archives and reports.
Decisions: xG Poisson settings stay frozen; only observed past dates train the model;
first forecast wins; unknown odds remain missing; no retrospective forecasts are scored.
Run: python -m src.pipeline.live_evaluation [--snapshot PATH] [--score-only]
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

from src.data_collection.live_sources import LIVE_DIR, capture_sources, digest, load_snapshot, upcoming_market
from src.models.benchmark import LABELS, summarize
from src.models.phase_b_models import fit_strengths, outcome_probs
from src.utils.config import BASE_DIR, DATA_DIR


def utc(value):
    stamp = pd.Timestamp(value)
    if stamp.tzinfo is None:
        raise ValueError("A timezone-aware UTC timestamp is required")
    return stamp.tz_convert("UTC")


def init_ledger(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS forecasts (
              protocol_id TEXT NOT NULL, match_id TEXT NOT NULL,
              recorded_at_utc TEXT NOT NULL, kickoff_utc TEXT NOT NULL,
              latest_training_date TEXT NOT NULL, training_rows INTEGER NOT NULL,
              snapshot TEXT NOT NULL, manifest_sha256 TEXT NOT NULL, state_sha256 TEXT NOT NULL,
              p_home REAL NOT NULL, p_draw REAL NOT NULL, p_away REAL NOT NULL,
              market_home REAL, market_draw REAL, market_away REAL,
              PRIMARY KEY (protocol_id, match_id)
            );
            CREATE TRIGGER IF NOT EXISTS forecasts_no_update BEFORE UPDATE ON forecasts
              BEGIN SELECT RAISE(ABORT, 'forecast ledger is append-only'); END;
            CREATE TRIGGER IF NOT EXISTS forecasts_no_delete BEFORE DELETE ON forecasts
              BEGIN SELECT RAISE(ABORT, 'forecast ledger is append-only'); END;
        """)


def append_forecast(path, protocol_id, match_id, recorded_at, kickoff, latest_training_date,
                    training_rows, snapshot, state_hash, probabilities, market=None):
    recorded, kickoff = utc(recorded_at), utc(kickoff)
    latest = pd.Timestamp(latest_training_date)
    if latest.tzinfo is not None:
        latest = latest.tz_convert("UTC").tz_localize(None)
    if recorded >= kickoff or kickoff - recorded > pd.Timedelta(hours=24) or latest.normalize() >= recorded.tz_localize(None).normalize():
        raise ValueError("Forecast must precede kickoff and use strictly prior calendar dates")
    manifest_path = Path(snapshot) / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    captured = utc(manifest["captured_at_utc"])
    if captured > recorded or (recorded - captured).total_seconds() > 900:
        raise ValueError("Forecast snapshot must be captured within the preceding 15 minutes")
    for source in manifest["sources"].values():
        if utc(source["retrieved_at_utc"]) > recorded:
            raise ValueError("A source was fetched after the forecast timestamp")
    p = np.asarray(probabilities, dtype=float)
    if p.shape != (3,) or not np.isfinite(p).all() or (p < 0).any() or not np.isclose(p.sum(), 1):
        raise ValueError("Invalid forecast probabilities")
    if market is not None:
        market = np.asarray(market, dtype=float)
        if market.shape != (3,) or not np.isfinite(market).all() or (market <= 0).any() or not np.isclose(market.sum(), 1):
            raise ValueError("Invalid observed market probabilities")
    init_ledger(path)
    values = (protocol_id, match_id, recorded.isoformat(), kickoff.isoformat(), str(latest.date()), int(training_rows),
              str(Path(snapshot).resolve()), digest(manifest_path), state_hash, *p.tolist(),
              *(market.tolist() if market is not None else [None, None, None]))
    with sqlite3.connect(path) as db:
        cursor = db.execute("INSERT OR IGNORE INTO forecasts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", values)
        return cursor.rowcount == 1


def freeze_protocol():
    selection_path = BASE_DIR / "experiments/phase_b_results.json"
    selection = json.loads(selection_path.read_text(encoding="utf-8"))["selection"]
    family = selection["validation_winner_standalone"]
    if family != "Opponent-adjusted xG Poisson":
        raise ValueError("The prospective runner requires an explicitly reviewed model family")
    history = DATA_DIR / "phase_b/history.csv"
    if digest(history) != selection["history_sha256"]:
        raise ValueError("Phase B history changed; do not silently alter the frozen protocol")
    contract = {"season": "2026-2027", "family": family, "configuration": selection["selected"][family]["config"],
                "history_sha256": digest(history), "phase_b_results_sha256": digest(selection_path),
                "model_code_sha256": digest(BASE_DIR / "src/models/phase_b_models.py"),
                "evaluation_code_sha256": digest(Path(__file__)),
                "source_code_sha256": digest(BASE_DIR / "src/data_collection/live_sources.py"),
                "training_history_days": 1095, "forecast_window_hours": 24,
                "max_snapshot_age_seconds": 900, "first_forecast_only": True,
                "primary_analysis": "After the 2026/27 season; interim metrics descriptive only, no tuning or promotion."}
    key = hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()
    path = LIVE_DIR / "protocol.json"
    LIVE_DIR.mkdir(exist_ok=True)
    if path.exists():
        protocol = json.loads(path.read_text(encoding="utf-8"))
        if protocol["protocol_id"] != key or protocol["contract"] != contract:
            raise ValueError("Frozen protocol changed; explicit version review required before new forecasts")
        return protocol
    protocol = {"protocol_id": key, "created_at_utc": datetime.now(timezone.utc).isoformat(), "contract": contract}
    with path.open("x", encoding="utf-8") as output:
        json.dump(protocol, output, indent=2)
    return protocol


def capture_forecasts(snapshot, protocol, fixtures, results):
    now = utc(datetime.now(timezone.utc))
    current_year = int(protocol["contract"]["season"][:4])
    if now < utc(protocol["created_at_utc"]):
        raise ValueError("Forecast precedes protocol registration")
    if not results.season.eq(protocol["contract"]["season"]).all():
        raise ValueError("Live source season does not match protocol")
    # Targeted windows are sourced kickoff times; already-known results cannot become forecasts.
    candidates = fixtures[(fixtures.kickoff_utc > now)
                          & (fixtures.kickoff_utc <= now + pd.Timedelta(hours=24))
                          & ~fixtures.fpl_finished & ~fixtures.index.isin(results.match_id)]
    path = LIVE_DIR / "forecasts.sqlite"
    init_ledger(path)
    eligible = len(candidates)
    with sqlite3.connect(path) as db:
        recorded_ids = {row[0] for row in db.execute("SELECT match_id FROM forecasts WHERE protocol_id = ?", [protocol["protocol_id"]])}
    candidates = candidates[~candidates.index.isin(recorded_ids)]
    if candidates.empty:
        return {"eligible_fixtures": eligible, "new_forecasts": 0}
    history = pd.read_csv(DATA_DIR / "phase_b/history.csv", parse_dates=["date"])
    if not (history.season < protocol["contract"]["season"]).all():
        raise ValueError("Historical baseline includes evaluation-season data")
    combined = pd.concat([history, results], ignore_index=True)
    if combined.match_id.duplicated().any():
        raise ValueError("Duplicate fixture identity across training sources")
    cutoff = now.tz_localize(None).normalize()
    train = combined[(combined.date < cutoff) & (combined.date >= cutoff - pd.Timedelta(days=1095))].copy()
    current_context = train[train.season.eq(f"{current_year}-{current_year + 1}")]
    if current_context.empty or current_context[["home_xg", "away_xg"]].isna().any().any():
        raise ValueError("Missing current-season xG context; forecast blocked")
    idx, theta = fit_strengths(train, cutoff, xi=protocol["contract"]["configuration"]["xi"], use_xg=True)
    state = {"cutoff_date": str(cutoff.date()), "latest_training_date": str(train.date.max().date()),
             "training_rows": len(train), "team_index": idx, "parameters": theta.tolist(),
             "history_sha256": protocol["contract"]["history_sha256"], "manifest_sha256": digest(Path(snapshot) / "manifest.json")}
    state_path = Path(snapshot) / "fit_state.json"
    with state_path.open("x", encoding="utf-8") as output:
        json.dump(state, output, indent=2)
    market = upcoming_market(snapshot, fixtures)
    n, added = len(idx), 0
    for match_id, fixture in candidates.iterrows():
        # New clubs must have observed current-season history; no cold-start guesses in this pilot.
        if fixture.home_team_id not in idx or fixture.away_team_id not in idx:
            continue
        h, a = idx[fixture.home_team_id], idx[fixture.away_team_id]
        lh = np.exp(theta[2 * n] + theta[2 * n + 1] + theta[h] - theta[n + a])
        la = np.exp(theta[2 * n] + theta[a] - theta[n + h])
        recorded = utc(datetime.now(timezone.utc))
        if recorded >= fixture.kickoff_utc:
            continue
        added += append_forecast(path, protocol["protocol_id"], match_id, recorded, fixture.kickoff_utc,
                                 train.date.max(), len(train), snapshot, digest(state_path),
                                 outcome_probs(lh, la), market.get(match_id))
    return {"eligible_fixtures": eligible, "new_forecasts": int(added)}


def score_forecasts(path, protocol_id, fixtures, results, now=None):
    now = utc(now if now is not None else datetime.now(timezone.utc))
    init_ledger(path)
    with sqlite3.connect(path) as db:
        forecasts = pd.read_sql_query("SELECT * FROM forecasts WHERE protocol_id = ? ORDER BY kickoff_utc, match_id", db, params=[protocol_id])
    result_map = results.set_index("match_id")
    accepted, pending, excluded = [], [], []
    for forecast in forecasts.itertuples():
        match_id = forecast.match_id
        origin = Path(forecast.snapshot)
        if digest(origin / "manifest.json") != forecast.manifest_sha256 or digest(origin / "fit_state.json") != forecast.state_sha256:
            raise ValueError(f"Forecast provenance changed: {match_id}")
        original_manifest = json.loads((origin / "manifest.json").read_text(encoding="utf-8"))
        for name, source in original_manifest["sources"].items():
            if digest(origin / name) != source["sha256"]:
                raise ValueError(f"Forecast source changed: {match_id}/{name}")
        if match_id not in fixtures.index:
            excluded.append({"match_id": match_id, "reason": "fixture no longer present"})
            continue
        official = fixtures.loc[match_id, "kickoff_utc"]
        if pd.isna(official) or utc(official) != utc(forecast.kickoff_utc):
            excluded.append({"match_id": match_id, "reason": "kickoff changed since capture"})
            continue
        if utc(forecast.recorded_at_utc) >= official:
            excluded.append({"match_id": match_id, "reason": "forecast was not captured before kickoff"})
            continue
        if official >= now or match_id not in result_map.index or not result_map.loc[match_id, "settlement_confirmed"]:
            pending.append(match_id)
            continue
        row = result_map.loc[match_id]
        label = "H" if row.home_goals > row.away_goals else "D" if row.home_goals == row.away_goals else "A"
        accepted.append((forecast, LABELS[label]))
    metrics, market_metrics, model_market_metrics = None, None, None
    if accepted:
        p = np.array([[f.p_home, f.p_draw, f.p_away] for f, _ in accepted])
        y = np.array([label for _, label in accepted])
        metrics = summarize(p, y)
        market_rows = [(f, label) for f, label in accepted if all(pd.notna(v) for v in [f.market_home, f.market_draw, f.market_away])]
        if market_rows:
            market_metrics = summarize(np.array([[f.market_home, f.market_draw, f.market_away] for f, _ in market_rows]),
                                       np.array([label for _, label in market_rows]))
            model_market_metrics = summarize(np.array([[f.p_home, f.p_draw, f.p_away] for f, _ in market_rows]),
                                              np.array([label for _, label in market_rows]))
    return {"protocol_id": protocol_id, "recorded_forecasts": len(forecasts), "scored_forecasts": len(accepted),
            "pending_match_ids": pending, "excluded": excluded, "model_metrics": metrics,
            "captured_market_metrics": market_metrics,
            "model_on_market_matches": model_market_metrics,
            "analysis_status": "Interim descriptive only; no promotion or tuning. No metrics exist until eligible forecasts settle."}


def run(snapshot=None, score_only=False):
    snapshot = Path(snapshot) if snapshot else capture_sources()
    manifest, fixtures, results, coverage = load_snapshot(snapshot)
    protocol = freeze_protocol()
    captured = {"new_forecasts": 0} if score_only else capture_forecasts(snapshot, protocol, fixtures, results)
    score = score_forecasts(LIVE_DIR / "forecasts.sqlite", protocol["protocol_id"], fixtures, results)
    report = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "snapshot": str(snapshot.resolve()),
              "manifest_sha256": digest(snapshot / "manifest.json"), "coverage": coverage,
              "capture": captured, "prospective_evaluation": score,
              "optional_source_errors": manifest["optional_source_errors"]}
    (snapshot / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (LIVE_DIR / "latest_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--score-only", action="store_true")
    args = parser.parse_args()
    run(args.snapshot, args.score_only)
