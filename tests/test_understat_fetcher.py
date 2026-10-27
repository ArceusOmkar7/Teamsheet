"""
tests/test_understat_fetcher.py
================================
Offline tests for the resumable Understat player-log fetcher (stubbed scraper, no network).
"""

import pandas as pd
import pytest

from src.data_collection import understat_player_fetcher as upf


def _player_rows(game_id, n_per_team=14):
    rows = [
        {"game_id": game_id, "team_id": t, "player_id": t * 1000 + p, "position": "MC", "minutes": 90,
         "goals": 0, "assists": 0, "shots": 1, "xg": 0.1, "xa": 0.05, "key_passes": 1}
        for t in (1, 2) for p in range(n_per_team)
    ]
    return pd.DataFrame(rows)


class StubUnderstat:
    def __init__(self, game_ids, broken=()):
        self.game_ids, self.broken, self.calls = game_ids, set(broken), []

    def read_schedule(self, include_matches_without_data=False):
        df = pd.DataFrame({"game_id": self.game_ids}); df.index.name = "game"; return df

    def read_player_match_stats(self, match_id):
        self.calls.append(match_id)
        if match_id in self.broken:
            raise ConnectionError("boom")
        return _player_rows(match_id)


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    monkeypatch.setattr(upf.time, "sleep", lambda s: None)


def test_resume_skips_games_already_on_disk(tmp_path):
    out = tmp_path / "logs.csv"
    stub = StubUnderstat([10, 11, 12])
    upf.fetch_player_logs(["2526"], out, understat=stub, pause=0)
    stub2 = StubUnderstat([10, 11, 12, 13])
    upf.fetch_player_logs(["2526"], out, understat=stub2, pause=0)
    assert stub2.calls == [13]
    assert pd.read_csv(out)["game_id"].nunique() == 4


def test_failures_raise_instead_of_passing_silently(tmp_path):
    out = tmp_path / "logs.csv"
    stub = StubUnderstat([10, 11], broken=[11])
    with pytest.raises(upf.IngestionError, match="1 of 2"):
        upf.fetch_player_logs(["2526"], out, understat=stub, pause=0)
    assert set(pd.read_csv(out)["game_id"]) == {10}  # good match still persisted


def test_validate_flags_short_squad():
    df = _player_rows(1, n_per_team=14)
    df = df[~((df.team_id == 2) & (df.player_id % 1000 >= 5))]  # team 2 left with 5 rows
    assert any("team 2" in p for p in upf.validate_match_rows(df))


def test_merge_into_raw_creates_combined_file_on_fresh_setup(tmp_path):
    new = tmp_path / "new.csv"
    raw = tmp_path / "raw.csv"
    _player_rows(10).to_csv(new, index=False)
    assert upf.merge_into_raw(new, raw) == 28
    assert upf.merge_into_raw(new, raw) == 0  # idempotent
