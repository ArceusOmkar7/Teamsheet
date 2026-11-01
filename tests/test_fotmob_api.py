"""Tests for the FotMob explorer API on a small synthetic table set."""

import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api import fotmob


def _tables(root):
    matches = pd.DataFrame({
        "match_id": [1, 2, 3], "season": [2021, 2021, 2021],
        "kickoff_utc": ["2021-08-14T14:00:00Z", "2021-08-21T14:00:00Z", "2021-08-28T14:00:00Z"],
        "coverage_level": ["xG"] * 3, "home_team_id": [10, 20, 10], "home_team": ["Ten", "Twenty", "Ten"],
        "home_score": [2, 0, 1], "away_team_id": [20, 10, 20], "away_team": ["Twenty", "Ten", "Twenty"],
        "away_score": [0, 0, 1], "home_coach": ["Boss", "Other", "Boss"], "away_coach": ["Other", "Interim", "Other"]})
    lineups = pd.DataFrame({
        "match_id": [1, 1, 2, 2, 3, 3, 1], "team_id": [10, 20, 20, 10, 10, 20, 10],
        "side": ["home", "away", "home", "away", "home", "away", "home"],
        "person_id": [None, 2, 2, 3, 1, 2, 100], "name": ["Boss", "Other", "Other", "Interim", "Boss", "Other", "Striker"],
        "role": ["coach"] * 6 + ["starter"], "formation": ["4-3-3"] * 7, "layout_x": [None] * 6 + [0.8],
        "layout_y": [None] * 6 + [0.5]})
    shots = pd.DataFrame({
        "id": [1, 2, 3, 4], "match_id": [1, 1, 1, 3], "teamId": [10, 10, 20, 10], "playerId": [100, 100, 200, 100],
        "playerName": ["Striker", "Striker", "Defender", "Striker"], "min": [10, 20, 30, 5], "minAdded": [None] * 4,
        "period": ["FirstHalf"] * 4, "x": [95.0, 90.0, 4.8, 99.0], "y": [34.0, 30.0, 34.0, 33.0],
        "expectedGoals": [0.5, 0.1, 0.0, 0.3], "expectedGoalsOnTarget": [0.9, None, None, 0.6],
        "eventType": ["Goal", "AttemptSaved", "Goal", "Goal"], "shotType": ["RightFoot"] * 4,
        "situation": ["RegularPlay", "RegularPlay", "RegularPlay", "Penalty"], "isOnTarget": [True, True, True, True],
        "isBlocked": [False, True, False, False], "isOwnGoal": [False, False, True, False],
        "isFromInsideBox": [True] * 4, "isSavedOffLine": [False] * 4, "keeperId": [None] * 4,
        "goalCrossedY": [34.0] * 4, "goalCrossedZ": [1.0] * 4})
    events = pd.DataFrame({"match_id": [1], "minute": [10], "added": [None], "type": ["goal"], "card": [None],
                           "side": ["home"], "person_id": [100], "name": ["Striker"], "own_goal": [False],
                           "home_score": [1], "away_score": [0]})
    player_stats = pd.DataFrame({"match_id": [1, 3], "team_id": [10, 10], "person_id": [100, 100], "name": ["Striker"] * 2,
                                 "minutes_played": [90, 90], "goals": [1, 1], "assists": [0, 0], "rating_title": [8.0, 7.0]})
    tables = {
        "matches": matches, "lineups": lineups, "shots": shots, "events": events, "player_match_stats": player_stats,
        "teams": pd.DataFrame({"team_id": [10, 20], "name": ["Ten", "Twenty"], "team_code": ["TEN", None]}),
        "team_match_stats": pd.DataFrame({"match_id": [1], "period": ["All"], "group": ["expected_goals"],
                                          "key": ["expected_goals"], "title": ["xG"], "home": ["0.55"], "away": ["0.00"]}),
        "people": pd.DataFrame({"person_id": [100, 1, 3], "name": ["Striker", "Boss", "Interim"],
                                "is_coach": [False, True, True], "birth_date": ["2000-01-01", None, None],
                                "height_cm": [180, None, None], "preferred_foot": ["Left", None, None],
                                "country": [None] * 3, "primary_position": ["striker", "coach", "coach"]}),
        "career": pd.DataFrame(columns=["person_id", "kind", "team_id", "team", "start_date", "end_date"]),
        "market_values": pd.DataFrame(columns=["person_id", "date", "value", "lower_bound", "upper_bound", "currency", "team_id"]),
    }
    for name, frame in tables.items():
        frame.to_csv(root / f"fotmob_{name}.csv", index=False)


@pytest.fixture
def client(tmp_path, monkeypatch):
    _tables(tmp_path)
    monkeypatch.setattr(fotmob, "RAW_FOTMOB_DIR", tmp_path)
    fotmob.load.cache_clear()
    app = FastAPI()
    app.include_router(fotmob.router, prefix="/api")
    yield TestClient(app)
    fotmob.load.cache_clear()


def test_match_centre_excludes_own_goals_and_labels_blocked_shots(client):
    m = client.get("/api/explorer/fotmob/matches/1").json()
    assert [s["outcome"] for s in m["shots"]] == ["Goal", "Blocked"]  # the own goal is not a shot
    assert m["home"]["xg"] == 0.55 and m["away"]["xg"] == 0.0  # FotMob team xG, not the 0.6 shot sum
    assert m["home"]["coach"]["name"] == "Boss" and m["home"]["starters"][0]["layout_x"] == 0.8
    assert m["events"][0]["person_id"] == 100
    assert client.get("/api/explorer/fotmob/matches/9").status_code == 404


def test_coach_spell_breaks_on_an_interim_and_keeps_name_only_coaches(client):
    spells = client.get("/api/explorer/fotmob/teams/10", params={"season": 2021}).json()["coaches"]
    assert [(s["name"], s["matches"]) for s in spells] == [("Boss", 1), ("Interim", 1), ("Boss", 1)]
    assert spells[0]["person_id"] == 1 and spells[2]["person_id"] is None  # the first Boss row had no id


def test_team_page_splits_shots_for_and_against(client):
    t = client.get("/api/explorer/fotmob/teams/10", params={"season": 2021}).json()
    assert t["summary_for"]["shots"] == 3 and t["summary_for"]["goals"] == 2 and t["summary_against"]["shots"] == 0
    assert t["squad"][0]["xg"] == 0.9 and t["team"]["code"] == "TEN"


def test_shot_explorer_filters_and_returns_columns(client):
    r = client.get("/api/explorer/fotmob/shots", params={"season": 2021, "situation": "Penalty"}).json()
    assert r["matched"] == 1 and r["columns"]["xg"] == [0.3] and r["columns"]["minute"] == [5]
    assert r["columns"]["goal_crossed_y"] == [34.0] and r["columns"]["goal_crossed_z"] == [1.0]
    against = client.get("/api/explorer/fotmob/shots", params={"season": 2021, "team": 20, "against": True}).json()
    assert against["matched"] == 3


def test_people_search_and_player_profile(client):
    rows = client.get("/api/explorer/fotmob/people", params={"q": "stri"}).json()["rows"]
    assert rows == [{"person_id": 100, "name": "Striker", "is_coach": False, "position": "striker",
                     "appearances": 2, "last_match": "2021-08-28"}]
    p = client.get("/api/explorer/fotmob/people/100").json()
    assert p["seasons"][0]["goals"] == 2 and p["seasons"][0]["xg"] == 0.9 and p["seasons"][0]["rating"] == 7.5
    assert len(p["shots"]) == 3


def test_team_page_defaults_to_the_latest_season(client):
    t = client.get("/api/explorer/fotmob/teams/10").json()
    assert t["season"] == 2021 and t["seasons"] == [2021]
    assert client.get("/api/explorer/fotmob/teams/10", params={"season": 2001}).status_code == 404


def test_coach_spells_key_on_id_across_spelling_variants():
    rows = pd.DataFrame({"match_id": [1, 2, 3], "team_id": [10, 10, 10], "side": ["home", "away", "home"],
                         "person_id": [7, 7, None], "name": ["José Mourinho", "Jose Mourinho", "Jose Mourinho"],
                         "date": ["2021-08-14", "2021-08-21", "2021-08-28"]})
    matches = pd.DataFrame({"match_id": [1, 2, 3], "home_score": [1, 0, 2], "away_score": [0, 0, 1],
                            "kickoff_utc": ["2021-08-14T14:00", "2021-08-21T14:00", "2021-08-28T14:00"]})
    spells = fotmob.coach_spells(rows, matches)
    assert len(spells) == 1 and spells.matches.iloc[0] == 3 and spells.wins.iloc[0] == 2
