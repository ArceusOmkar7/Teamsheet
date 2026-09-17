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
