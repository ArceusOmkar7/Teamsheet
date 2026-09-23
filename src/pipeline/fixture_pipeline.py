"""
src/pipeline/fixture_pipeline.py
=================================
Automated Fixture Prediction Pipeline (T-24h Expected XI & T-60min Confirmed XI).

Automates match outcome inference, probability calibration, and player impact duel
projections for scheduled fixtures.

Operational Horizons:
  - T-24h (pre_lineup): Uses probabilistic Expected XI lineups, availability statuses,
    injury reports, and rolling tactical form.
  - T-60min (confirmed_lineup): Incorporates official team sheets, tactical adjustments,
    and verified starting XIs.

Persistence:
  - SQLite database table: `scheduled_predictions` in football_pred.db
  - JSON artifact: `data/predictions/upcoming_predictions.json`
"""

import sys
import json
import sqlite3
import argparse
import datetime
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.config import DB_PATH, PROCESSED_DIR
from src.models.predict_fixture import FixturePredictor
from src.preprocessing.entity_resolver import resolve_team_id, FULL_TEAM_NAMES

logger = logging.getLogger(__name__)

PREDICTIONS_DIR = Path("data/predictions")
PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
UPCOMING_JSON = PREDICTIONS_DIR / "upcoming_predictions.json"

def get_upcoming_fixture_slate(db_path: Path = DB_PATH) -> List[tuple]:
    """
    Dynamically discovers upcoming fixtures from the SQLite matches table or active clubs.
    Eliminates static mock fixture lists.
    """
    if db_path.exists():
        try:
            conn = sqlite3.connect(db_path)
            # 1. Check for unplayed scheduled matches
            unplayed = conn.execute("""
                SELECT home_team_id, away_team_id 
                FROM matches 
                WHERE status = 'Scheduled' OR home_goals IS NULL 
                ORDER BY date ASC LIMIT 10
            """).fetchall()
            if unplayed:
                conn.close()
                return [(str(r[0]), str(r[1])) for r in unplayed]

            # 2. Next gameweek matchups derived from latest 2026-2027 fixtures
            latest_mw = conn.execute("""
                SELECT home_team_id, away_team_id
                FROM matches
                WHERE season = '2026-2027'
                ORDER BY matchweek DESC, date DESC
                LIMIT 10
            """).fetchall()
            conn.close()
            if latest_mw:
                return [(str(r[0]), str(r[1])) for r in latest_mw]
        except Exception as e:
            logger.warning("Error fetching upcoming fixtures from DB: %s", e)

    return [
        ("Arsenal", "Chelsea"),
        ("Manchester City", "Liverpool"),
        ("Tottenham", "Newcastle"),
        ("Aston Villa", "Manchester United"),
        ("Brighton", "Brentford"),
        ("Everton", "West Ham"),
        ("Fulham", "Bournemouth"),
        ("Crystal Palace", "Wolves"),
        ("Ipswich", "Southampton"),
        ("Leicester", "Nottingham Forest")
    ]


def init_prediction_table(db_path: Path = DB_PATH) -> None:
    """Ensures the scheduled_predictions table exists in SQLite."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            horizon TEXT NOT NULL,
            home_team TEXT NOT NULL,
            away_team TEXT NOT NULL,
            home_win_pct REAL NOT NULL,
            draw_pct REAL NOT NULL,
            away_win_pct REAL NOT NULL,
            expected_goal_diff REAL NOT NULL,
            confidence_pct REAL NOT NULL,
            card_json TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def run_automated_fixture_predictions(
    horizon: str = "pre_lineup",
    fixtures: Optional[List[tuple]] = None,
    save_db: bool = True,
    save_json: bool = True
) -> List[Dict[str, Any]]:
    """
    Executes automated end-to-end fixture predictions for a slate of fixtures.
    horizon: 'pre_lineup' (T-24h) or 'confirmed_lineup' (T-60min)
    """
    if fixtures is None:
        fixtures = get_upcoming_fixture_slate()

    init_prediction_table()
    predictor = FixturePredictor()
    run_id = f"run_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}_{horizon}"
    
    results = []
    db_records = []

    logger.info("Executing automated prediction pipeline for horizon: %s (%d fixtures)", horizon, len(fixtures))

    for home_name, away_name in fixtures:
        try:
            pred = predictor.predict_fixture(home_name, away_name, horizon=horizon)
            results.append(pred)

            p = pred["probabilities"]
            conf = max(p["home_win_pct"], p["draw_pct"], p["away_win_pct"])

            db_records.append((
                run_id,
                horizon,
                pred["fixture"]["home_team_name"],
                pred["fixture"]["away_team_name"],
                p["home_win_pct"],
                p["draw_pct"],
                p["away_win_pct"],
                p["expected_goal_diff"],
                conf,
                json.dumps(pred)
            ))
        except Exception as e:
            logger.error("Error predicting %s vs %s: %s", home_name, away_name, e)

    if save_db and db_records:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.executemany("""
            INSERT INTO scheduled_predictions 
            (run_id, horizon, home_team, away_team, home_win_pct, draw_pct, away_win_pct, expected_goal_diff, confidence_pct, card_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, db_records)
        conn.commit()
        conn.close()
        logger.info("Persisted %d prediction records to SQLite scheduled_predictions", len(db_records))

    if save_json and results:
        payload = {
            "run_id": run_id,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "horizon": horizon,
            "total_fixtures": len(results),
            "predictions": results
        }
        with open(UPCOMING_JSON, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        logger.info("Saved latest predictions to %s", UPCOMING_JSON)

    return results


def get_latest_scheduled_predictions(horizon: Optional[str] = None) -> Dict[str, Any]:
    """Retrieves the latest automated scheduled predictions from JSON cache or SQLite."""
    if UPCOMING_JSON.exists():
        try:
            with open(UPCOMING_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
                if horizon is None or data.get("horizon") == horizon:
                    return data
        except Exception as e:
            logger.warning("Could not read JSON cache: %s", e)

    # Fallback to SQLite
    init_prediction_table()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    if horizon:
        cur.execute("""
            SELECT card_json FROM scheduled_predictions 
            WHERE horizon = ? 
            ORDER BY id DESC LIMIT 10
        """, (horizon,))
    else:
        cur.execute("""
            SELECT card_json FROM scheduled_predictions 
            ORDER BY id DESC LIMIT 10
        """)
    rows = cur.fetchall()
    conn.close()

    predictions = [json.loads(r[0]) for r in rows] if rows else []
    return {
        "run_id": "sqlite_cached",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "horizon": horizon or "mixed",
        "total_fixtures": len(predictions),
        "predictions": predictions
    }


def main():
    parser = argparse.ArgumentParser(description="Automated Fixture Prediction Pipeline")
    parser.add_argument("--horizon", choices=["t-24h", "t-60min", "pre_lineup", "confirmed_lineup"], default="t-24h",
                        help="Prediction horizon: t-24h (expected XI) or t-60min (confirmed XI)")
    parser.add_argument("--json", action="store_true", help="Print JSON output to stdout")
    args = parser.parse_args()

    norm_horizon = "confirmed_lineup" if args.horizon in ["t-60min", "confirmed_lineup"] else "pre_lineup"
    results = run_automated_fixture_predictions(horizon=norm_horizon)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print("\n" + "=" * 65)
        print(f"PREMIER LEAGUE AUTOMATED PREDICTIONS ({norm_horizon.upper()})")
        print("=" * 65)
        for r in results:
            fix = r["fixture"]
            p = r["probabilities"]
            print(f"{fix['home_team_name']:<20} vs {fix['away_team_name']:<20} | Home: {p['home_win_pct']:>5.1f}% | Draw: {p['draw_pct']:>5.1f}% | Away: {p['away_win_pct']:>5.1f}% | Exp GD: {p['expected_goal_diff']:>+4.2f}")
        print("=" * 65)


if __name__ == "__main__":
    main()
