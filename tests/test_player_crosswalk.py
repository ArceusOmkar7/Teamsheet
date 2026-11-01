"""
tests/test_player_crosswalk.py
===============================
Crosswalk rules (synthetic data) and a regression test that the squad shown for a club only
contains players whose current (open) squad spell is at that club (#0004).
"""

import pandas as pd
import pytest

from src.preprocessing.player_crosswalk import build_crosswalk, build_squad_membership
from src.utils.config import PROCESSED_DIR


def _fpl(rows):
    df = pd.DataFrame(rows, columns=["id", "code", "first_name", "second_name", "web_name", "team_id", "status"])
    df["fpl_id"] = "FPL_" + df["id"]
    df["full_name"] = df["first_name"] + " " + df["second_name"]
    return df


def _und(rows):
    df = pd.DataFrame(rows, columns=["player_id", "player", "team", "date"])
    df["game"] = df["date"] + " x-y"
    df["team_id"] = df["team"]
    df["understat_id"] = "UND_" + df["player_id"]
    return df


def test_reep_link_and_name_fallback_rules():
    fpl = _fpl([
        ["1", "100", "Cole", "Palmer", "Palmer", "CHE", "a"],        # Reep link
        ["2", "200", "Dan", "Burn", "Burn", "NCA", "a"],              # exact name, same club -> fallback link
        ["3", "300", "John", "Smith", "Smith", "ARS", "a"],           # exact name, other club -> review only
    ])
    und = _und([
        ["10", "Cole Palmer", "CHE", "2026-05-01"],
        ["20", "Dan Burn", "NCA", "2026-05-01"],
        ["30", "John Smith", "EVE", "2026-05-01"],
    ])
    reep = pd.DataFrame({"key_opta_numeric": ["100"], "key_understat": ["10"]})
    xwalk, review = build_crosswalk(fpl, und, reep)
    assert dict(zip(xwalk.fpl_id, xwalk.understat_id)) == {"FPL_1": "UND_10", "FPL_2": "UND_20"}
    assert review["fpl_id"].tolist() == ["FPL_3"]


def test_squad_spells_split_on_transfer_and_open_spell_from_snapshot():
    und = _und([
        ["10", "A", "BHA", "2021-08-01"], ["10", "A", "BHA", "2022-05-01"],
        ["10", "A", "CHE", "2022-08-01"], ["10", "A", "CHE", "2026-05-01"],
    ])
    fpl = _fpl([["1", "100", "A", "B", "B", "CHE", "a"], ["2", "200", "C", "D", "D", "ARS", "u"]])
    xwalk = pd.DataFrame({"fpl_id": ["FPL_1", "FPL_2"], "understat_id": ["UND_10", "UND_99"]})
    sq = build_squad_membership(und, fpl, xwalk, "2026-09-18")
    hist = sq[sq.source == "understat_appearances"]
    assert hist[["team_id", "from_date", "to_date"]].values.tolist() == [
        ["BHA", "2021-08-01", "2022-05-01"], ["CHE", "2022-08-01", "2026-05-01"]]
    open_spells = sq[sq.to_date.isna()]
    assert open_spells[["player_id", "team_id"]].values.tolist() == [["UND_10", "CHE"]]  # status 'u' excluded


@pytest.mark.skipif(not (PROCESSED_DIR / "squad_membership.csv").exists(), reason="crosswalk not built")
def test_live_predicted_squads_use_verified_rosters_and_exclude_absences():
    from src.models.predict_fixture import FixturePredictor
    p = FixturePredictor()
    projector = p.player_projector
    for team, fotmob_team in projector.teams.items():
        members, blocked, _ = projector.eligibility.resolve(
            int(fotmob_team), pd.Timestamp.today().strftime("%Y-%m-%d"), pd.Timestamp.now(tz="UTC"), True)
        for player in p._predict_team_players(team, "__future_fixture__"):
            pid = int(player["player_id"].removeprefix("FM_"))
            assert pid in members and pid not in blocked, (team, player["name"])
