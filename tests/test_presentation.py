"""Presentation identity regressions: no season-ID guesses or current-coach leakage."""
import csv
from datetime import date, datetime, timezone
import gzip
import json

import pytest

from src.api import presentation as p


def write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "RAW_FOTMOB_DIR", tmp_path)
    monkeypatch.setattr(p, "FPL_PATH", tmp_path / "fpl.json")
    monkeypatch.setattr(p, "REEP_PATH", tmp_path / "reep.csv")
    p.identities.cache_clear()
    p.match_history.cache_clear()
    write_csv(tmp_path / "fotmob_teams.csv", [{"team_id": 1, "name": "One", "team_code": "ONE"},
                                             {"team_id": 2, "name": "Two", "team_code": "TWO"}])
    write_csv(tmp_path / "fotmob_matches.csv", [
        {"kickoff_utc": "2020-05-01T15:00:00Z", "home_team_id": 1, "away_team_id": 2,
         "home_coach": "Old Manager", "home_coach_id": "11.0", "away_coach": "Other Manager", "away_coach_id": ""},
        {"kickoff_utc": "2026-10-31T15:00:00Z", "home_team_id": 1, "away_team_id": 2,
         "home_coach": "Recent Manager", "home_coach_id": "12.0", "away_coach": "New Opponent", "away_coach_id": "22"}])
    yield tmp_path
    p.identities.cache_clear()
    p.match_history.cache_clear()


def capture(root, stamp, manager="Current Manager"):
    path = root / "roster_snapshots/1" / f"{stamp}.json.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        json.dump({"team_id": 1, "page": {"fallback": {"team-1": {
            "details": {"id": 1}, "squad": {"squad": [{"title": "coach", "members": [{"id": 13, "name": manager}]}]}
        }}}}, stream)


def test_historical_manager_uses_exact_match_not_current_roster(source):
    capture(source, "20261101T120000.000000Z")
    now = datetime(2026, 11, 1, 13, tzinfo=timezone.utc)
    home = p.manager_for(1, 2, date(2020, 5, 1), now)
    assert home["name"] == "Old Manager"
    assert home["person_id"] == "11"
    assert home["scope"] == "match_record"
    assert p.manager_for(2, 1, date(2020, 5, 1), now)["person_id"] is None


def test_current_manager_refresh_future_and_stale_captures(source):
    now = datetime(2026, 11, 1, 13, tzinfo=timezone.utc)
    capture(source, "20261101T120000.000000Z")
    capture(source, "20261102T120000.000000Z", "Future Manager")
    assert p.manager_for(1, 2, date(2026, 11, 3), now)["name"] == "Current Manager"
    later = datetime(2026, 11, 15, 13, tzinfo=timezone.utc)
    old = p.manager_for(1, 2, date(2026, 11, 16), later)
    assert old["name"] == "Recent Manager"
    assert old["scope"] == "last_recorded"


def test_same_day_match_does_not_claim_pre_match_coach(source):
    now = datetime(2026, 10, 31, 13, tzinfo=timezone.utc)
    manager = p.manager_for(1, 2, date(2026, 10, 31), now)
    assert manager["name"] == "Old Manager"
    assert manager["scope"] == "last_recorded"


def test_photo_links_include_departed_players_and_reject_ambiguous_aliases(source):
    write_csv(source / "fotmob_player_crosswalk.csv", [
        {"person_id": 100, "understat_id": "UND_50", "opta_id": 700, "fpl_id": 1},
        {"person_id": 101, "understat_id": "UND_51", "opta_id": 701, "fpl_id": 2},
        {"person_id": 102, "understat_id": "UND_52", "opta_id": 702, "fpl_id": 3},
        {"person_id": 103, "understat_id": "UND_52", "opta_id": 703, "fpl_id": 4}])
    write_csv(p.REEP_PATH, [{"key_understat": 60, "key_opta_numeric": 701}])
    p.FPL_PATH.write_text(json.dumps({"elements": [
        {"id": 999, "code": 700, "photo": "700.jpg"},  # stable code despite season id changing
        {"id": 2, "code": 999, "photo": "999.jpg"}  # recycled id must not map to player 101
    ]}), encoding="utf-8")
    catalog = p.get_identities()
    assert catalog["clubs"]["ONE"]["badge"].endswith("/1.png")
    assert catalog["people"]["UND_50"]["fallback"].endswith("/p700.png")
    assert catalog["people"]["UND_51"] == {"fotmob_id": 101, "fallback": None}
    assert catalog["people"]["UND_60"] == {"fotmob_id": 101, "fallback": None}
    assert "UND_52" not in catalog["people"]


def test_missing_sources_return_empty_identities_and_unrecorded_managers(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "RAW_FOTMOB_DIR", tmp_path)
    monkeypatch.setattr(p, "FPL_PATH", tmp_path / "missing.json")
    monkeypatch.setattr(p, "REEP_PATH", tmp_path / "missing.csv")
    p.identities.cache_clear()
    p.match_history.cache_clear()
    assert p.get_identities() == {"clubs": {}, "people": {}}
    assert p.get_managers("UNKNOWN", "OTHER", date(2020, 1, 1)) == {"home": None, "away": None}
    p.identities.cache_clear()
    p.match_history.cache_clear()
