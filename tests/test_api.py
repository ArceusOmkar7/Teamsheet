import pytest
from fastapi.testclient import TestClient
from src.api.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert data["predictor_initialized"] is True

def test_get_teams(client):
    response = client.get("/api/teams")
    assert response.status_code == 200
    teams = response.json()
    assert len(teams) >= 20
    codes = [t["code"] for t in teams]
    assert "ARS" in codes
    assert "MCI" in codes

def test_get_fixtures(client):
    response = client.get("/api/fixtures?limit=10")
    assert response.status_code == 200
    fixtures = response.json()
    assert len(fixtures) == 10
    first = fixtures[0]
    assert "match_id" in first
    assert "home_team_code" in first
    assert "away_team_code" in first

def test_predict_custom_fixture(client):
    payload = {
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "horizon": "pre_lineup"
    }
    response = client.post("/api/predict/custom", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "fixture" in data
    assert "probabilities" in data
    assert "players" in data
    
    probs = data["probabilities"]
    assert probs["home_win_pct"] > 0
    assert probs["draw_pct"] > 0
    assert probs["away_win_pct"] > 0
    total_pct = probs["home_win_pct"] + probs["draw_pct"] + probs["away_win_pct"]
    assert abs(total_pct - 100.0) < 1.0

def test_predict_custom_fixture_identical_teams_rejected(client):
    payload = {
        "home_team": "ARS",
        "away_team": "ARS",
        "horizon": "pre_lineup"
    }
    response = client.post("/api/predict/custom", json=payload)
    assert response.status_code == 400

def test_predict_match_by_id(client):
    payload = {
        "match_id": "2024_SOU_VS_ARS",
        "horizon": "pre_lineup"
    }
    response = client.post("/api/predict/match", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["fixture"]["match_id"] == "2024_SOU_VS_ARS"
    assert data["fixture"]["home_team_code"] == "SOU"
    assert data["fixture"]["away_team_code"] == "ARS"

def test_get_models_overview(client):
    response = client.get("/api/models/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["total_matches"] > 0
    assert len(data["model_benchmarks"]) > 0
    assert "pre_lineup_features" in data["features_count"]

def test_get_freeze_frames(client):
    response = client.get("/api/data/freeze-frames")
    assert response.status_code == 200
    ffs = response.json()
    assert len(ffs) >= 4
    first = ffs[0]
    assert "id" in first
    assert "shooter" in first
    assert "goalkeeper" in first
    assert "defenders" in first
    assert "teammates" in first
    assert "tactical_analysis" in first

def test_get_features_summary(client):
    response = client.get("/api/data/features/summary")
    assert response.status_code == 200
    summary = response.json()
    assert "elo_diff" in summary
    assert "tactical_transition_pace_diff" in summary
    assert "defensive_compactness_home" in summary
    assert "high_speed_running_diff" in summary
    assert summary["elo_diff"]["count"] > 0

def test_query_features(client):
    response = client.get("/api/data/features/query?limit=10&min_matchweek=1&max_matchweek=10")
    assert response.status_code == 200
    data = response.json()
    assert "records" in data
    assert len(data["records"]) <= 10
    if len(data["records"]) > 0:
        first = data["records"][0]
        assert "match_id" in first
        assert "home_team_id" in first
        assert "elo_diff" in first

def test_get_team_tactical_profile_is_retired(client):
    # Proxy profiles were retired (#0027); observed club stats live in the explorer.
    response = client.get("/api/data/teams/tactical-profile?team_code=ARS")
    assert response.status_code == 410

def test_get_upcoming_predictions(client):
    # Only source-verified scheduled fixtures are served (#0018); none means an explicit warning.
    response = client.get("/api/predictions/upcoming")
    assert response.status_code == 200
    data = response.json()
    assert "predictions" in data
    if not data["predictions"]:
        assert data["warning"]

def test_lifespan_skips_startup_ingestion_when_disabled(monkeypatch):
    # The startup delta check hits live sources and writes live-evaluation snapshots (#0035).
    import asyncio
    import src.api.main as main
    calls = []

    def record(app):
        calls.append(app)
        return asyncio.sleep(0)

    monkeypatch.setattr(main, "FixturePredictor", lambda: object())
    monkeypatch.setattr(main, "_startup_delta_check", record)
    monkeypatch.setenv("TEAMSHEET_SKIP_STARTUP_INGESTION", "1")
    with TestClient(main.app):
        pass
    assert calls == []

    monkeypatch.delenv("TEAMSHEET_SKIP_STARTUP_INGESTION")
    with TestClient(main.app):
        pass
    assert len(calls) == 1
