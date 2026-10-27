"""Point-in-time squad value tests; the toy clubs/players here are tests, never data."""

import pandas as pd
import pytest

from src.features import squad_value as sv

TRANSFERS = pd.DataFrame([
    # player 1: club 11 -> loan to 22 -> back to 11
    {"tm_player_id": 1, "date": "2020-07-01", "from_club_id": 99, "to_club_id": 11},
    {"tm_player_id": 1, "date": "2021-01-15", "from_club_id": 11, "to_club_id": 22},
    {"tm_player_id": 1, "date": "2021-06-30", "from_club_id": 22, "to_club_id": 11},
    # player 2: joins 11 on 2020-08-10; one row with an unknown month is dropped
    {"tm_player_id": 2, "date": "2020-08-10", "from_club_id": 33, "to_club_id": 11},
    {"tm_player_id": 2, "date": "2015-00-01", "from_club_id": 44, "to_club_id": 33},
])
VALUES = pd.DataFrame([
    {"tm_player_id": 1, "date": "2020-06-01", "value_eur": 10_000_000, "club_name": "x", "tm_club_id": 11, "source": "t"},
    {"tm_player_id": 1, "date": "2020-08-10", "value_eur": 12_000_000, "club_name": "x", "tm_club_id": 11, "source": "t"},
    {"tm_player_id": 2, "date": "2020-01-01", "value_eur": 5_000_000, "club_name": "x", "tm_club_id": 33, "source": "t"},
])


@pytest.fixture
def values(tmp_path, monkeypatch):
    monkeypatch.setattr(sv, "CODE_TO_TM", {"AAA": 11, "BBB": 22})
    TRANSFERS.to_csv(tmp_path / "tm_transfers.csv", index=False)
    VALUES.to_csv(tmp_path / "tm_market_values.csv", index=False)
    pd.DataFrame({"season": [2020], "tm_club_id": [11], "club_name": ["x"]}).to_csv(tmp_path / "tm_club_seasons.csv", index=False)
    pd.DataFrame({"season": [2020], "tm_club_id": [11], "tm_player_id": [1]}).to_csv(tmp_path / "tm_squads.csv", index=False)
    return sv.SquadValues(tmp_path)


def test_membership_uses_only_moves_strictly_before_the_date(values):
    assert set(values.members(11, pd.Timestamp("2020-08-10"))) == {1}  # player 2 joins that day
    assert set(values.members(11, pd.Timestamp("2020-08-11"))) == {1, 2}
    assert set(values.members(11, pd.Timestamp("2021-03-01"))) == {2}  # player 1 on loan at 22
    assert set(values.members(22, pd.Timestamp("2021-03-01"))) == {1}
    assert set(values.members(11, pd.Timestamp("2021-07-01"))) == {1, 2}  # loan ended


def test_origin_club_holds_the_player_before_his_first_move(values):
    assert set(values.members(99, pd.Timestamp("2020-06-30"))) == {1}
    assert 2 in values.members(33, pd.Timestamp("2020-08-01"))  # the unknown-month row is dropped


def test_squad_value_uses_latest_valuation_strictly_before_the_date(values):
    q = pd.DataFrame({"team_id": ["AAA", "AAA", "BBB"], "date": ["2020-08-10", "2020-08-11", "2019-01-01"]})
    out = values.squad_values(q)
    assert out.value_eur.tolist()[:2] == [10_000_000, 17_000_000]  # 8-10 value hidden on 8-10, visible on 8-11
    assert out.n_players.tolist() == [1, 2, 0] and pd.isna(out.value_eur.iloc[2])


def test_club_codes_must_match_the_results_history():
    clubs = pd.DataFrame({"season": [2020, 2020], "tm_club_id": [11, 31]})
    sv.validate_club_codes(clubs, {"2020-2021": {"ARS", "LIV"}})
    with pytest.raises(ValueError, match="disagree"):
        sv.validate_club_codes(clubs, {"2020-2021": {"ARS", "MCI"}})
    with pytest.raises(ValueError, match="without a team code"):
        sv.validate_club_codes(pd.DataFrame({"season": [2020], "tm_club_id": [123456]}), {})
