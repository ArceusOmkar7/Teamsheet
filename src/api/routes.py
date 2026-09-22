import sqlite3
import json
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, Request

from src.utils.config import DB_PATH, MODELS_DIR
from src.preprocessing.entity_resolver import FULL_TEAM_NAMES
from src.api.schemas import (
    CustomPredictionRequest,
    MatchIdPredictionRequest,
    TeamItem,
    FixtureSummary,
    PredictionResponse,
    SystemOverviewResponse,
    BenchmarkMetric,
)

router = APIRouter(prefix="/api")

@router.get("/health")
def health_check(request: Request):
    has_predictor = hasattr(request.app.state, "predictor") and request.app.state.predictor is not None
    return {
        "status": "online",
        "service": "Premier League Match Prediction API",
        "predictor_initialized": has_predictor
    }

def _load_team_status():
    """Helper to determine active, promoted, and relegated teams from matches database."""
    active_teams = set()
    promoted_teams = set()
    latest_seasons = {}
    current_season = "2026-2027"

    if DB_PATH.exists():
        try:
            con = sqlite3.connect(DB_PATH)
            cur = con.cursor()
            max_s_row = cur.execute("SELECT MAX(season) FROM matches").fetchone()
            if max_s_row and max_s_row[0]:
                current_season = max_s_row[0]
            
            cur_rows = cur.execute("SELECT DISTINCT home_team_id FROM matches WHERE season = ?", (current_season,)).fetchall()
            active_teams = {r[0] for r in cur_rows}
            
            # Previous season to detect newly promoted clubs
            prev_s = "2025-2026"
            prev_rows = cur.execute("SELECT DISTINCT home_team_id FROM matches WHERE season = ?", (prev_s,)).fetchall()
            prev_teams = {r[0] for r in prev_rows}
            promoted_teams = active_teams - prev_teams

            max_rows = cur.execute("SELECT home_team_id, MAX(season) FROM matches GROUP BY home_team_id").fetchall()
            latest_seasons = {r[0]: r[1] for r in max_rows}
            con.close()
        except Exception:
            pass

    teams = []
    for code, name in FULL_TEAM_NAMES.items():
        is_active = code in active_teams if active_teams else True
        last_s = latest_seasons.get(code, current_season)
        is_prom = code in promoted_teams
        status = "Active (Premier League)" if is_active else f"Relegated (Last EPL: {last_s})"
        if is_prom:
            status = "Newly Promoted (Premier League)"

        teams.append(
            TeamItem(
                code=code,
                name=name,
                is_active=is_active,
                status=status,
                last_season=last_s,
                is_promoted=is_prom
            )
        )

    # Sort so active clubs appear first (alphabetized), then relegated clubs
    return sorted(teams, key=lambda t: (not t.is_active, t.name))

@router.get("/teams", response_model=List[TeamItem])
def get_teams(active_only: bool = Query(False, description="Filter only active Premier League clubs")):
    """Returns list of Premier League clubs with 3-letter code, full name, and active/relegation status."""
    all_teams = _load_team_status()
    if active_only:
        return [t for t in all_teams if t.is_active]
    return all_teams

@router.get("/fixtures", response_model=List[FixtureSummary])
def get_fixtures(
    season: Optional[str] = Query(None, description="Season e.g. '2024-2025'"),
    matchweek: Optional[int] = Query(None, description="Matchweek number (1-38)"),
    team: Optional[str] = Query(None, description="Team 3-letter code e.g. 'ARS'"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Retrieves fixtures from the SQLite database with optional filters."""
    if not DB_PATH.exists():
        raise HTTPException(status_code=500, detail="Database not found")

    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    
    query = """
        SELECT m.match_id, m.season, m.matchweek, m.date, m.home_team_id, m.away_team_id,
               m.venue, m.home_goals, m.away_goals, m.home_xg, m.away_xg, m.status,
               ml.result_label
        FROM matches m
        LEFT JOIN match_labels ml ON m.match_id = ml.match_id
        WHERE 1=1
    """
    params = []

    if season:
        query += " AND m.season = ?"
        params.append(season)
    if matchweek:
        query += " AND m.matchweek = ?"
        params.append(matchweek)
    if team:
        team_code = team.upper()
        query += " AND (m.home_team_id = ? OR m.away_team_id = ?)"
        params.extend([team_code, team_code])

    query += " ORDER BY m.date DESC, m.matchweek DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    try:
        cur = con.execute(query, params)
        rows = cur.fetchall()
        fixtures = []
        for r in rows:
            h_code = r["home_team_id"]
            a_code = r["away_team_id"]
            fixtures.append(
                FixtureSummary(
                    match_id=r["match_id"],
                    season=r["season"],
                    matchweek=int(r["matchweek"] or 1),
                    date=str(r["date"]),
                    home_team_code=h_code,
                    home_team_name=FULL_TEAM_NAMES.get(h_code, h_code),
                    away_team_code=a_code,
                    away_team_name=FULL_TEAM_NAMES.get(a_code, a_code),
                    home_goals=r["home_goals"],
                    away_goals=r["away_goals"],
                    home_xg=r["home_xg"],
                    away_xg=r["away_xg"],
                    venue=r["venue"],
                    status=r["status"],
                    result_label=r["result_label"],
                )
            )
        return fixtures
    finally:
        con.close()

@router.post("/predict/custom", response_model=PredictionResponse)
def predict_custom_fixture(req: CustomPredictionRequest, request: Request):
    """Generates synthetic pre-match inference for any custom home vs away matchup."""
    predictor = getattr(request.app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="Inference engine not ready")

    if req.home_team.strip().upper() == req.away_team.strip().upper():
        raise HTTPException(status_code=400, detail="Home team and away team cannot be identical")

    try:
        result = predictor.predict_fixture(
            home_team=req.home_team,
            away_team=req.away_team,
            horizon=req.horizon
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")

@router.post("/predict/match", response_model=PredictionResponse)
def predict_match_by_id(req: MatchIdPredictionRequest, request: Request):
    """Runs inference on a specific historical or scheduled fixture from the dataset."""
    predictor = getattr(request.app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="Inference engine not ready")

    try:
        result = predictor.predict_by_match_id(
            match_id=req.match_id,
            horizon=req.horizon
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")

@router.get("/models/overview", response_model=SystemOverviewResponse)
def get_system_overview():
    """Provides model metadata, benchmark evaluation metrics, and dataset stats."""
    meta_path = MODELS_DIR / "model_metadata.json"
    meta = {}
    if meta_path.exists():
        with open(meta_path, "r") as f:
            meta = json.load(f)

    benchmarks_raw = meta.get("phase5d_holdout_results", {})
    display_names = {
        "catboost": "CatBoost Classifier",
        "xgboost": "XGBoost Classifier",
        "lightgbm": "LightGBM Classifier",
        "match_ordinal_net": "MatchOrdinalNet (PyTorch MLP)",
        "ensemble_weighted_blend": "Weighted Blend (SOTA Production)",
        "ensemble_gbdt_trio": "GBDT Trio Ensemble",
        "calibrated_gbdt_ensemble": "Calibrated GBDT Ensemble (Temp Scaled)",
        "ensemble_simple_blend": "Simple Average Blend",
        "bet365_market_odds": "Bet365 Closing Market Odds (Baseline)",
    }

    benchmarks: List[BenchmarkMetric] = []
    for k, v in benchmarks_raw.items():
        if not isinstance(v, dict):
            continue
        benchmarks.append(
            BenchmarkMetric(
                model_name=k,
                display_name=display_names.get(k, k.replace("_", " ").title()),
                log_loss=v.get("log_loss"),
                brier_score=v.get("brier_score"),
                ece=v.get("ece"),
                accuracy_pct=v.get("acc_thresholded") or v.get("acc_std"),
                macro_f1_pct=v.get("macro_f1_thresholded") or v.get("macro_f1_std"),
                draw_recall_pct=v.get("draw_recall_thresholded"),
                draw_precision_pct=v.get("draw_precision_thresholded"),
                notes=f"Temp: {v.get('temperature')}" if "temperature" in v else None
            )
        )

    # Sort so SOTA is at top, followed by market baseline and individual models
    def sort_key(b: BenchmarkMetric):
        if "weighted_blend" in b.model_name:
            return 0
        if "calibrated_gbdt" in b.model_name:
            return 1
        if "market_odds" in b.model_name:
            return 2
        return 3
    benchmarks.sort(key=sort_key)

    total_matches = 1900
    seasons = ["2020-2021", "2021-2022", "2022-2023", "2023-2024", "2024-2025"]
    if DB_PATH.exists():
        try:
            con = sqlite3.connect(DB_PATH)
            total_matches = con.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
            s_rows = con.execute("SELECT DISTINCT season FROM matches ORDER BY season DESC").fetchall()
            seasons = [r[0] for r in s_rows]
            con.close()
        except Exception:
            pass

    teams = _load_team_status()

    features_count = {
        "pre_lineup_features": len(meta.get("pre_lineup_features", [])),
        "conf_lineup_features": len(meta.get("conf_lineup_features", [])),
        "player_features": len(meta.get("player_features", [])),
        "phase5d_features": len(meta.get("phase5d_features", [])),
    }

    return SystemOverviewResponse(
        total_matches=total_matches,
        seasons=seasons,
        teams=teams,
        model_benchmarks=benchmarks,
        features_count=features_count
    )
