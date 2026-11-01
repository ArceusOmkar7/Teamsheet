import pytest
import numpy as np
import json
from src.models.predict_fixture import FixturePredictor

@pytest.fixture(scope="module")
def predictor():
    return FixturePredictor()

def test_predictor_initialization(predictor):
    """Verifies that predictor successfully loads neural models, scalers, and calibrators."""
    assert predictor.model_m_pre is not None
    assert predictor.model_m_conf is not None
    assert predictor.model_player is not None
    assert predictor.calibrator_pre.get_temperature() > 0.0
    assert predictor.calibrator_conf.get_temperature() > 0.0

def test_predict_by_match_id(predictor):
    """Verifies predictions generated from an existing match fixture in the dataset."""
    sample_match_id = "2024_SOU_VS_ARS"
    res = predictor.predict_by_match_id(sample_match_id, horizon="pre_lineup")
    
    assert res["fixture"]["match_id"] == sample_match_id
    assert res["fixture"]["home_team_code"] == "SOU"
    assert res["fixture"]["away_team_code"] == "ARS"
    
    probs = res["probabilities"]
    prob_sum = probs["home_win_pct"] + probs["draw_pct"] + probs["away_win_pct"]
    assert np.isclose(prob_sum, 100.0, atol=0.2), f"Probabilities do not sum to 100%: {prob_sum}"
    
    assert probs["over_2_5_pct"] + probs["under_2_5_pct"] == pytest.approx(100.0, abs=0.2)
    assert isinstance(probs["expected_goal_diff"], float)
    
    # Verify player predictions
    players = res["players"]
    if predictor.player_projection_warning:
        assert players["home_players"] == [] and players["away_players"] == []
        assert res["player_projection_warning"] == predictor.player_projection_warning
    else:
        assert len(players["home_players"]) > 0
        assert len(players["away_players"]) > 0
    
    for p in players["home_players"] + players["away_players"]:
        assert 0 <= p["expected_minutes"] <= 90
        assert p["goal_involvement_pct"] is None or 0.0 <= p["goal_involvement_pct"] <= 100.0
        assert 0 <= p["starting_probability_pct"] <= p["appearance_probability_pct"] <= 100

def test_predict_fixture_custom_teams(predictor):
    """Verifies prediction for arbitrary team names (e.g. Manchester City vs Liverpool)."""
    res = predictor.predict_fixture("Man City", "Liverpool", horizon="pre_lineup")
    
    assert res["fixture"]["home_team_code"] == "MCI"
    assert res["fixture"]["away_team_code"] == "LIV"
    
    probs = res["probabilities"]
    prob_sum = probs["home_win_pct"] + probs["draw_pct"] + probs["away_win_pct"]
    assert np.isclose(prob_sum, 100.0, atol=0.2)

def test_card_formatting_and_json(predictor):
    """Verifies that card string rendering and JSON export are valid."""
    res = predictor.predict_fixture("Arsenal", "Chelsea")
    card_text = predictor.format_card(res)
    
    assert "PREMIER LEAGUE MATCH PREDICTION CARD" in card_text
    assert "Arsenal (ARS) vs Chelsea (CHE)" in card_text
    assert "CALIBRATED MATCH OUTCOME" in card_text
    
    # JSON serialization check
    json_str = json.dumps(res)
    assert len(json_str) > 100
