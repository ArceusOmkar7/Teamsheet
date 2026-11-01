import numpy as np
import pandas as pd

from src.models.lineup_layout import position_lineup


def lineup(day="2026-10-25", match=1):
    names = ["Alisson", "Araujo", "Jacquet", "Van Dijk", "Kerkez", "Gravenberch", "Mac Allister",
             "Barcola", "Wirtz", "Gakpo", "Isak"]
    positions = [11, 32, 34, 36, 38, 64, 66, 83, 85, 87, 115]
    xs = [.1] + [.292] * 4 + [.485] * 2 + [.678] * 3 + [.87]
    ys = [.5, .875, .625, .375, .125, .7, .3, .837, .5, .163, .5]
    return pd.DataFrame([dict(person_id=i, name=name, date=day, match_id=match, team_id=1,
                              role="starter", formation="4-2-3-1", position_id=pid,
                              usual_position_id=0 if i == 0 else 1 if i < 5 else 2 if i < 7 else 3,
                              layout_x=x, layout_y=y) for i, (name, pid, x, y) in enumerate(zip(names, positions, xs, ys))])


def selected():
    # Selection probability order deliberately puts the CB before the full-backs.
    return pd.DataFrame({"person_id": [3, 0, 2, 5, 6, 4, 1, 7, 10, 8, 9], "p_start": np.linspace(.99, .5, 11)})


def test_cb_central_fullbacks_wide_and_am_behind_striker():
    chosen = selected()
    out, context = position_lineup(chosen, lineup(), 1, "2026-11-01")
    assert out.person_id.tolist() == chosen.person_id.tolist()  # never rerank the evaluated XI
    assert out.p_start.tolist() == chosen.p_start.tolist()
    p = out.set_index("person_id")
    assert p.loc[3, "lineup_position"] == "CB"
    assert .3 < p.loc[3, "pitch_y"] < .7
    assert p.loc[1, "lineup_position"] == "RB" and p.loc[1, "pitch_y"] > .8
    assert p.loc[4, "lineup_position"] == "LB" and p.loc[4, "pitch_y"] < .2
    assert p.loc[8, "lineup_position"] == "AM" and p.loc[8, "pitch_x"] < p.loc[10, "pitch_x"]
    assert p.loc[8, "pitch_y"] == .5
    assert context["formation"] == "4-2-3-1" and context["source_date"] == "2026-10-25"


def test_future_and_same_day_formation_cannot_change_layout():
    original, metadata = position_lineup(selected(), lineup(), 1, "2026-11-01")
    future = lineup("2026-11-01", 2)
    future["layout_y"] = 1 - future.layout_y
    future["formation"] = "4-4-2"
    new, new_metadata = position_lineup(selected(), pd.concat([lineup(), future]), 1, "2026-11-01")
    pd.testing.assert_frame_equal(original, new)
    assert metadata == new_metadata


def test_incompatible_xi_is_not_forced_into_fake_positions():
    events = lineup()
    extra = events.iloc[[3]].assign(person_id=20)  # another CB, no recorded RB role
    extra["date"] = "2026-10-20"
    chosen = selected().replace({"person_id": {1: 20}})
    out, context = position_lineup(chosen, pd.concat([events, extra]), 1, "2026-11-01")
    assert out.person_id.tolist() == chosen.person_id.tolist()
    assert out.pitch_x.isna().all()
    assert out.set_index("person_id").loc[20, "position"] == "CB"
    assert context["status"] == "unavailable"


def test_formation_selector_chooses_winger_over_surplus_striker():
    events = lineup()
    extra = events.iloc[[-1]].assign(person_id=20, date="2026-10-20", match_id=2)
    pool = pd.DataFrame({"person_id": list(range(11)) + [20], "p_start": [.9] * 11 + [.95]})
    pool.loc[pool.person_id.eq(9), "p_start"] = .4  # lower-probability actual LW
    out, context = position_lineup(pool, pd.concat([events, extra]), 1, "2026-11-01", choose=True)
    assert len(out) == 11 and out.person_id.nunique() == 11
    assert 9 in set(out.person_id) and 10 not in set(out.person_id)
    assert out.set_index("person_id").loc[20, "lineup_position"] == "ST"
    assert out.set_index("person_id").loc[9, "lineup_position"] == "LW"
    assert context["status"] == "positioned"


def test_old_incomplete_and_unknown_layout_evidence_is_withheld():
    for events in [lineup("2020-01-01"), lineup().iloc[:-1], lineup().assign(position_id=np.nan),
                   lineup().assign(layout_y=.5), lineup().assign(formation="unknown")]:
        out, context = position_lineup(selected(), events, 1, "2026-11-01")
        assert context["status"] == "unavailable"
        assert out.pitch_x.isna().all()
    assert position_lineup(selected().iloc[:-1], lineup(), 1, "2026-11-01")[1]["status"] == "unavailable"


def test_dated_squad_position_can_fill_missing_role_but_future_listing_cannot():
    events = lineup()
    chosen = selected().replace({"person_id": {7: 20}})
    chosen["position_options"] = ""
    chosen["position_options_as_of"] = "2026-10-31T12:00:00Z"
    chosen.loc[chosen.person_id.eq(20), "position_options"] = "ST,CAM,RW"
    out, context = position_lineup(chosen, events, 1, "2026-11-01", choose=True)
    assert context["status"] == "positioned"
    assert out.set_index("person_id").loc[20, "lineup_position"] == "RW"
    chosen["position_options_as_of"] = "2026-11-02T12:00:00Z"
    assert position_lineup(chosen, events, 1, "2026-11-01", choose=True)[1]["status"] == "unavailable"


def test_real_liverpool_previous_lineup_positions():
    from src.models.player_selection import load_events
    events = load_events()
    prior = events[events.team_id.eq(8650) & events.date.lt("2026-11-01") & events.role.eq("starter")]
    latest = prior.sort_values(["date", "match_id"]).iloc[-1].match_id
    xi = prior[prior.match_id.eq(latest)].sort_values("person_id", ascending=False)
    out, context = position_lineup(xi[["person_id", "name"]], events, 8650, "2026-11-01")
    van_dijk = out[out.name.str.contains("van Dijk")].iloc[0]
    assert van_dijk.lineup_position == "CB" and .3 < van_dijk.pitch_y < .7
    assert context["status"] == "positioned"
