"""Tests for the FotMob table parsers and crosswalks."""

import pandas as pd
import pytest

from src.data_collection import fotmob_tables as ft

MATCH = {
    "content": {
        "lineup": {
            "homeTeam": {"id": 1, "formation": "4-3-3", "coach": {"id": 10, "name": "Coach A"},
                         "starters": [{"id": 100, "name": "Starter", "positionId": 11, "shirtNumber": "1",
                                       "performance": {"rating": 7.1,
                                                       "substitutionEvents": [{"time": 70, "type": "subOut"}]}}],
                         "subs": [{"id": 101, "name": "Sub", "performance": {
                             "substitutionEvents": [{"time": 70, "type": "subIn"}]}}],
                         "unavailable": [{"id": 102, "name": "Injured"}]},
            "awayTeam": {"id": 2, "coach": {"name": "No Id Coach"}, "starters": [], "subs": []},
        },
        "playerStats": {"100": {"id": 100, "optaId": "4242", "teamId": 1, "name": "Starter", "isGoalkeeper": False,
                                "stats": [{"key": "top_stats", "stats": {
                                    "Minutes played": {"key": "minutes_played", "stat": {"value": 70, "type": "integer"}},
                                    "Accurate passes": {"key": "accurate_passes",
                                                        "stat": {"value": 21, "total": 24, "type": "fractionWithPercentage"}},
                                    "Shotmap": {"key": None, "stat": {"value": 1, "type": "boolean"}}}}]}},
        "shotmap": {"shots": [{"id": 9, "teamId": 1, "playerId": 100, "min": 12, "expectedGoals": 0.3,
                               "eventType": "Goal", "fullName": "ignored"}]},
        "stats": {"Periods": {"All": {"stats": [{"key": "top_stats", "stats": [
            {"key": "shots", "title": "Shots", "stats": [None, None]},
            {"key": "expected_goals", "title": "xG", "stats": ["1.88", "0.20"]}]}]}}},
    }
}

PERSON = {"data": {
    "id": 100, "name": "Starter", "isCoach": False, "birthDate": {"utcTime": "2000-07-21T00:00:00.000Z"},
    "playerInformation": [{"title": "Height", "value": {"numberValue": 195}},
                          {"title": "Preferred foot", "value": {"fallback": "Left"}}],
    "positionDescription": {"primaryPosition": {"key": "striker"}},
    "marketValues": {"values": [{"date": "2017-01-01T00:00:00+00:00", "value": 110000, "lowerBound": 80000,
                                 "upperBound": 130000, "currency": "EUR", "teamId": 9917, "source": "scisports"}]},
    "careerHistory": {"careerItems": {"senior": {"teamEntries": [
        {"teamId": 8456, "team": "Manchester City", "startDate": "2022-07-01T00:00:00", "endDate": None,
         "appearances": "209", "goals": "175"},
        {"teamId": 31, "team": "Leicester City", "startDate": 1550966400000, "endDate": 1551225600000}]}}},
}}


def test_parse_lineups_keeps_starters_subs_coach_and_never_unavailable():
    rows = ft.parse_lineups(5, MATCH)
    assert [(r["person_id"], r["role"]) for r in rows] == [(10, "coach"), (100, "starter"), (101, "sub"),
                                                           (None, "coach")]
    assert rows[1]["sub_out_minute"] == 70 and rows[2]["sub_in_minute"] == 70
    assert rows[1]["formation"] == "4-3-3" and rows[1]["rating"] == 7.1


def test_parse_player_stats_flattens_values_and_fraction_totals():
    (row,) = ft.parse_player_stats(5, MATCH)
    assert row["minutes_played"] == 70 and row["accurate_passes"] == 21 and row["accurate_passes_total"] == 24
    assert row["opta_id"] == "4242" and None not in row


def test_parse_shots_and_team_stats():
    (shot,) = ft.parse_shots(5, MATCH)
    assert shot["expectedGoals"] == 0.3 and shot["match_id"] == 5 and "fullName" not in shot
    assert ft.parse_team_stats(5, MATCH) == [{"match_id": 5, "period": "All", "group": "top_stats",
                                              "key": "expected_goals", "title": "xG", "home": "1.88", "away": "0.20"}]


def test_parse_person_reads_profile_dated_values_and_career():
    person, values, career = ft.parse_person(PERSON)
    assert person == {"person_id": 100, "name": "Starter", "is_coach": False, "birth_date": "2000-07-21",
                      "height_cm": 195, "preferred_foot": "Left", "country": None, "primary_position": "striker"}
    assert values[0]["date"] == "2017-01-01" and values[0]["source"] == "scisports"
    assert career[0]["start_date"] == "2022-07-01" and career[0]["end_date"] is None
    assert (career[1]["start_date"], career[1]["end_date"]) == ("2019-02-24", "2019-02-27")


def test_match_crosswalk_joins_by_team_id_across_name_changes():
    fotmob = pd.DataFrame({"match_id": [1, 2], "kickoff_utc": ["2011-08-13T14:00:00Z", "2021-08-14T14:00:00Z"],
                           "home_team_id": [8602, 8602], "away_team_id": [9825, 9825]})
    fd = pd.DataFrame({"date": ["2011-08-13", "2021-08-14"], "HomeTeam": ["Wolves", "Wolves"],
                       "AwayTeam": ["Arsenal", "Arsenal"]})
    ours = pd.DataFrame({"match_id": ["2021_WOL_VS_ARS"], "date": ["2021-08-14"], "home_team_id": ["WOL"],
                         "away_team_id": ["ARS"]})
    # Arsenal never plays at home here, so give the map one Arsenal home date.
    fotmob = pd.concat([fotmob, pd.DataFrame({"match_id": [3], "kickoff_utc": ["2021-08-21T14:00:00Z"],
                                              "home_team_id": [9825], "away_team_id": [8602]})])
    fd = pd.concat([fd, pd.DataFrame({"date": ["2021-08-21"], "HomeTeam": ["Arsenal"], "AwayTeam": ["Wolves"]})])
    ours = pd.concat([ours, pd.DataFrame({"match_id": ["2021_ARS_VS_WOL"], "date": ["2021-08-21"],
                                          "home_team_id": ["ARS"], "away_team_id": ["WOL"]})])
    out = ft.build_match_crosswalk(fotmob, fd, ours).set_index("fotmob_match_id")
    assert out.loc[1, "fd_home_team"] == "Wolves" and pd.isna(out.loc[1, "match_id"])
    assert out.loc[2, "match_id"] == "2021_WOL_VS_ARS" and out.loc[3, "match_id"] == "2021_ARS_VS_WOL"


def test_team_name_map_raises_on_an_unmapped_name():
    fotmob = pd.DataFrame({"date": ["2021-08-14"], "home_team_id": [8602]})
    names = pd.DataFrame({"date": ["2021-08-14", "2021-08-15"], "HomeTeam": ["Wolves", "Nowhere"]})
    with pytest.raises(ValueError, match="Nowhere"):
        ft._team_name_map(names, fotmob, "HomeTeam")


def test_player_crosswalk_links_opta_id_to_fpl_code():
    stats = pd.DataFrame({"person_id": [100, 100, 200, 0, 0, 300, 300],
                          "opta_id": ["4242", 4242, "99", "1", "2", "5", "6"]})
    fpl = pd.DataFrame({"fpl_id": ["FPL_1"], "fpl_code": [4242], "understat_id": ["UND_7"]})
    out = ft.build_player_crosswalk(stats, fpl).set_index("person_id")
    assert out.loc[100, "fpl_id"] == "FPL_1" and out.loc[100, "understat_id"] == "UND_7"
    assert pd.isna(out.loc[200, "fpl_id"])
    assert 0 not in out.index and 300 not in out.index  # placeholder id and ambiguous person


def test_parse_events_keeps_goals_and_cards_not_shootouts():
    props = {"content": {"matchFacts": {"events": {"events": [
        {"type": "Goal", "time": 45, "overloadTime": 1, "isHome": True, "player": {"id": 5, "name": "A"},
         "homeScore": 1, "awayScore": 0, "ownGoal": None},
        {"type": "Card", "time": 65, "isHome": False, "playerId": 6, "nameStr": "B", "card": "Yellow", "player": {}},
        {"type": "Substitution", "time": 70},
        {"type": "Goal", "time": 120, "isPenaltyShootoutEvent": True, "player": {"id": 7}}]}}}}
    rows = ft.parse_events(9, props)
    assert [(r["type"], r["person_id"], r["side"]) for r in rows] == [("goal", 5, "home"), ("card", 6, "away")]
    assert rows[0]["added"] == 1 and rows[1]["card"] == "Yellow" and rows[1]["name"] == "B"


def test_build_teams_maps_fotmob_ids_to_codes_and_latest_names():
    fotmob = pd.DataFrame({"kickoff_utc": ["2011-08-13", "2021-08-14"], "home_team_id": [8602, 8602],
                           "home_team": ["Wolverhampton", "Wolverhampton Wanderers"],
                           "away_team_id": [9825, 9825], "away_team": ["Arsenal", "Arsenal"]})
    cw = pd.DataFrame({"home_team_id": [8602, 8602], "fd_home_team": ["Wolves", "Wolves"],
                       "away_team_id": [9825, 9825], "fd_away_team": ["Arsenal", "Arsenal"]})
    out = ft.build_teams(fotmob, cw).set_index("team_id")
    assert out.loc[8602, "name"] == "Wolverhampton Wanderers" and out.loc[8602, "team_code"] == "WOL"
    assert out.loc[9825, "team_code"] == "ARS"
