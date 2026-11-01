"""Eligibility uses complete dated captures, not names or retrospective health lists."""
import gzip
import json

import pandas as pd

from src.models.player_eligibility import Eligibility
from src.models.player_selection import SelectionProjector
from src.features.expected_xi import select_expected_xi


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        json.dump(value, stream)


def roster(root, when="2026-11-01T08:00:00Z", injured=(1,), ids=range(1, 13)):
    members = [{"id": pid, "name": f"Player {pid}", "positionId": 0 if pid in (1, 2) else 1,
                "injured": pid in injured} for pid in ids]
    stamp = pd.Timestamp(when)
    path = root / "roster_snapshots" / "100" / f"{stamp.strftime('%Y%m%dT%H%M%SZ')}.json.gz"
    write(path, {"team_id": 100, "fetched_at_utc": stamp.isoformat(), "page": {
        "fallback": {"team-100": {"details": {"id": 100}, "squad": {"squad": [
            {"title": "players", "members": members}]}}}}})
    return path


def availability(root, when, unavailable, match=500, opponent=200, started=False):
    stamp = pd.Timestamp(when)
    write(root / "snapshots" / str(match) / f"{stamp.strftime('%Y%m%dT%H%M%SZ')}.json.gz",
          {"general": {"matchId": match, "matchTimeUTCDate": "2026-11-02T15:00:00Z", "started": started},
           "content": {"lineup": {"homeTeam": {"id": 100, "unavailable": [
               {"id": pid, "name": f"Player {pid}", "unavailability": {"type": reason}} for pid, reason in unavailable]},
                                  "awayTeam": {"id": opponent, "unavailable": []}}}})


def resolve(root, date="2026-11-02", known="2026-11-01T12:00:00Z", live=True, opponent=200):
    return Eligibility(root).resolve(100, date, known, live, opponent)


def test_roster_injuries_and_fixture_suspensions(tmp_path):
    roster(tmp_path)
    availability(tmp_path, "2026-11-01T07:00:00Z", [(5, "suspension"), (8, "injury")])
    members, blocked, context = resolve(tmp_path)
    assert set(members) == set(range(1, 13))
    assert set(blocked) == {1, 5}  # Newer roster clears the older fixture injury for player 8.
    assert blocked[5]["reason"] == "suspension"
    assert context["status"] == "verified"


def test_latest_complete_empty_list_clears_older_absences(tmp_path):
    roster(tmp_path)
    availability(tmp_path, "2026-11-01T09:00:00Z", [(1, "injury"), (5, "suspension")])
    availability(tmp_path, "2026-11-01T10:00:00Z", [])
    assert resolve(tmp_path)[1] == {}


def test_no_future_or_post_kickoff_snapshot_can_change_forecast(tmp_path):
    roster(tmp_path, injured=())
    availability(tmp_path, "2026-11-01T13:00:00Z", [(5, "suspension")])
    availability(tmp_path, "2026-11-02T16:00:00Z", [(6, "injury")], started=True)
    assert resolve(tmp_path)[1] == {}
    assert resolve(tmp_path, known="2026-11-03T12:00:00Z", live=False)[1] == {5: {
        "person_id": 5, "name": "Player 5", "reason": "suspension"}}


def test_suspension_for_different_opponent_does_not_apply(tmp_path):
    roster(tmp_path, injured=())
    availability(tmp_path, "2026-11-01T09:00:00Z", [(5, "suspension")], opponent=300)
    assert resolve(tmp_path)[1] == {}
    _, blocked, context = Eligibility(tmp_path).resolve(
        100, "2026-11-02", "2026-11-01T12:00:00Z", True, 200, hypothetical=True)
    assert blocked[5]["reason"] == "suspension"
    assert any("hypothetical" in note for note in context["notes"])


def test_missing_stale_or_corrupt_live_roster_withholds_xi(tmp_path):
    assert resolve(tmp_path)[0] == {}
    roster(tmp_path, when="2026-10-01T08:00:00Z")
    assert resolve(tmp_path)[2]["status"] == "withheld"
    path = roster(tmp_path)
    path.write_bytes(b"corrupt")
    assert resolve(tmp_path)[2]["status"] == "withheld"


def test_current_roster_cannot_change_historical_forecast(tmp_path):
    roster(tmp_path)
    members, blocked, _ = resolve(tmp_path, date="2025-08-01", known="2025-08-01T00:00:00Z", live=False)
    assert members is None and not blocked


def test_real_prediction_path_excludes_departed_and_injured_players(tmp_path):
    roster(tmp_path, ids=range(1, 14))  # 13 is a new arrival, 14 has departed.
    p = SelectionProjector.__new__(SelectionProjector)
    p.teams, p.understat, p.performance, p.states = {"CHE": 100}, {}, None, {}
    p.eligibility = Eligibility(tmp_path)
    p.bundle = {"selection": None, "conditional": {
        "start_minutes": {"model": None, "prior": 90.}, "sub_minutes": {"model": None, "prior": 20.}}}
    events = []
    for pid in [1, 2, *range(3, 13), 14]:
        start = int(pid not in (2, 14))
        events.append({"person_id": pid, "team_id": 100, "date": "2026-10-31", "match_id": 1,
                       "name": f"Player {pid}", "usual_position_id": 0 if pid in (1, 2) else 1,
                       "start": start, "appear": start, "status": 2 * start,
                       "role": "starter" if start else "sub", "minutes_played": 90 if start else 0,
                       "impact": 1., "gi": 0.})
    p.events = pd.DataFrame(events)
    frame = p.predict("CHE", "2026-11-02", known_at="2026-11-01T12:00:00Z")
    assert 1 not in set(frame.person_id) and 14 not in set(frame.person_id)
    assert 13 in set(frame.person_id)  # Current new arrivals are not omitted from selection.
    xi, _ = select_expected_xi(frame, ["p_start", "p_appear"])
    assert xi.loc[xi.role_group.eq("GK"), "person_id"].tolist() == [2]
    assert any(x["person_id"] == 14 and x["reason"] == "not in current squad" for x in frame.attrs["eligibility"]["excluded"])
    roster(tmp_path, injured=(1, 2), ids=range(1, 14))
    no_keeper = p.predict("CHE", "2026-11-02", known_at="2026-11-01T12:00:00Z")
    assert no_keeper.empty and no_keeper.attrs["eligibility"]["status"] == "withheld"
    historical = p.predict("CHE", "2026-11-01", known_at="2026-11-01T12:00:00Z", historical=True)
    assert {1, 14}.issubset(set(historical.person_id))
    assert 13 not in set(historical.person_id)
    assert historical.attrs["eligibility"]["historical"]
