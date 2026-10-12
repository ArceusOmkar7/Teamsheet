"""
tests/test_expected_xi.py
==========================
Pre-match pool must use only earlier appearances (#0006); Expected XI must be position-constrained (#0004).
"""

import pandas as pd

from src.features.expected_xi import build_prematch_pool, select_expected_xi


def _row(match_id, date, player, team, is_home, start_rate=1.0, role="CM"):
    return {"match_id": match_id, "date": date, "player_id": player, "team_id": team, "is_home": is_home,
            "start_rate_last_5": start_rate, "perf_score_last_5": 1.0, "role_group": role}


def test_pool_excludes_same_match_and_same_day_and_follows_transfers():
    pf = pd.DataFrame([
        _row("m1", "2024-01-01", "a", "ARS", 1), _row("m1", "2024-01-01", "b", "CHE", 0),
        _row("m2", "2024-01-08", "a", "ARS", 1), _row("m2", "2024-01-08", "c", "ARS", 1),   # c debuts in m2
        _row("m3", "2024-01-08", "b", "LIV", 0),                                             # b moved, same day as m2
        _row("m4", "2024-01-15", "a", "ARS", 1),
    ])
    pool = build_prematch_pool(pf)
    members = lambda m: sorted(pool.loc[pool.match_id == m, "player_id"])
    assert members("m1") == []            # nobody has appeared before
    assert members("m2") == ["a"]         # c only appears in m2 itself, so not in m2's pool
    assert members("m4") == ["a", "c"]
    assert "b" not in members("m3")       # b's LIV debut is m3 itself; earlier club was CHE


def test_pool_window_drops_long_gone_players():
    pf = pd.DataFrame([_row("m1", "2020-01-01", "old", "ARS", 1), _row("m2", "2021-06-01", "new", "ARS", 1),
                       _row("m3", "2021-06-08", "new", "ARS", 1)])
    pool = build_prematch_pool(pf)
    assert sorted(pool.loc[pool.match_id == "m3", "player_id"]) == ["new"]


def test_xi_has_one_keeper_and_minimum_defenders():
    rows = [_row("m", "d", f"gk{i}", "T", 1, 0.9 - i * 0.01, "GK") for i in range(4)]
    rows += [_row("m", "d", f"cm{i}", "T", 1, 0.8, "CM") for i in range(12)]
    rows += [_row("m", "d", f"cb{i}", "T", 1, 0.1, "CB") for i in range(4)]
    starters, bench = select_expected_xi(pd.DataFrame(rows))
    assert len(starters) == 11
    assert (starters.role_group == "GK").sum() == 1 and starters.loc[starters.role_group == "GK", "player_id"].item() == "gk0"
    assert (starters.role_group == "CB").sum() == 3
    assert len(bench) == 20 - 11


def test_xi_is_independent_of_input_row_order():
    rows = [_row("m", "d", f"p{i:02d}", "T", 1, 0.5, "CM") for i in range(15)]   # every player tied
    rows += [_row("m", "d", "gk", "T", 1, 0.5, "GK")] + [_row("m", "d", f"cb{i}", "T", 1, 0.5, "CB") for i in range(3)]
    df = pd.DataFrame(rows)
    a, _ = select_expected_xi(df)
    b, _ = select_expected_xi(df.sample(frac=1, random_state=7))
    assert a["player_id"].tolist() == b["player_id"].tolist()
