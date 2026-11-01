"""Selection must learn missed matches and never observe the target lineup."""
import hashlib
import json

import numpy as np
import pandas as pd
import pytest
import joblib

from src.models.player_selection import (
    ARTIFACT, FEATURES, History, SelectionProjector, build_rows, load_events, evaluate, probabilities, project,
)
from src.features.expected_xi import select_expected_xi
from src.utils.config import MODELS_DIR


def squad(date, starters, bench=(12,), match=1):
    records = []
    for pid in list(starters) + list(bench):
        start = int(pid in starters)
        records.append(dict(person_id=pid, team_id=1, date=date, season=2024,
                            match_id=match, name=f"Player {pid}", usual_position_id=0 if pid in (1, 12) else 1 if pid < 6 else 2,
                            role="starter" if start else "sub", start=start, appear=start,
                            status=2 * start, minutes_played=90 if start else np.nan,
                            impact=1. if start else np.nan, gi=0. if start else np.nan))
    return pd.DataFrame(records)


def test_unused_and_absent_games_reduce_selection_rates():
    state = History()
    state.update(squad("2024-08-01", range(1, 12)))
    state.update(squad("2024-08-08", range(1, 12), bench=()))
    pool = state.pool(1, "2024-08-15").set_index("person_id")
    assert pool.loc[1, "start_5"] == 1
    assert pool.loc[12, "start_5"] == 0
    assert pool.loc[12, "appear_5"] == 0
    assert pool.loc[12, "bench_5"] == .5
    assert pool.loc[12, "days_since_squad"] == 14


def test_target_and_future_lineups_cannot_change_features():
    first = squad("2024-08-01", range(1, 12))
    second = squad("2024-08-08", range(2, 13), bench=(1,), match=2)
    future = squad("2024-08-15", range(1, 12), match=3)
    rows, _, _ = build_rows(pd.concat([first, second, future]))
    # Keep exactly 11 starters, changing which goalkeeper starts.
    changed = squad("2024-08-08", range(1, 12), bench=(12,), match=2)
    new, _, _ = build_rows(pd.concat([first, changed]))
    pd.testing.assert_frame_equal(rows.loc[rows.match_id.eq(2), FEATURES].reset_index(drop=True),
                                  new[FEATURES].reset_index(drop=True))
    assert (rows.history_as_of < rows.date).all()


def test_transfer_removes_player_from_former_club():
    state = History()
    state.update(squad("2024-08-01", range(1, 12)))
    transfer = squad("2024-08-08", range(1, 12), bench=()).copy()
    transfer["team_id"] = 2
    state.update(transfer)
    assert state.pool(1, "2024-08-09").person_id.tolist() == [12]
    assert state.pool(1, "2025-08-01").empty


@pytest.fixture(scope="module")
def projector():
    return SelectionProjector()


def test_raya_selected_over_kepa_with_sourced_probabilities(projector):
    frame = projector.predict("ARS", "2026-11-01")
    raya = frame[frame.person_id.eq(562727)].iloc[0]
    kepa = frame[frame.person_id.eq(317564)].iloc[0]
    assert raya.p_start > kepa.p_start
    assert raya.pred_mins > kepa.pred_mins
    xi, _ = select_expected_xi(frame, ["p_start", "p_appear"])
    assert xi.loc[xi.role_group.eq("GK"), "person_id"].tolist() == [562727]
    assert ((frame.p_start >= 0) & (frame.p_start <= frame.p_appear) & (frame.p_appear <= 1 + 1e-12)).all()
    assert frame.pred_mins.between(0, 90).all()
    assert frame.pred_gi_pct.dropna().between(0, 100).all()


def test_inference_ignores_target_and_future_events(projector):
    before = projector.predict("ARS", "2025-08-01")
    other = SelectionProjector()
    other.events = other.events[other.events.date.lt("2025-08-01")].copy()
    pd.testing.assert_frame_equal(before, other.predict("ARS", "2025-08-01"))


def test_performance_is_appearance_weighted_and_missing_links_are_withheld(projector):
    frame = projector.predict("ARS", "2026-11-01")
    ids = frame.person_id.map(projector.understat)
    conditional = projector.performance.predict(set(ids.dropna()), "2026-11-01").set_index("player_id")
    for row in frame.itertuples():
        pid = projector.understat.get(row.person_id)
        if pid in conditional.index:
            assert row.pred_perf == pytest.approx(conditional.loc[pid, "pred_perf"] * row.p_appear)
            assert row.pred_gi_pct == pytest.approx(conditional.loc[pid, "pred_gi_pct"] * row.p_appear)
        else:
            assert pd.isna(row.pred_perf) and pd.isna(row.pred_gi_pct)


def test_artifact_evaluation_and_fit_boundary():
    report = json.loads((MODELS_DIR / "player_selection_report.json").read_text())
    assert report["fit_through"] < "2024-08-01"
    assert hashlib.sha256((MODELS_DIR / ARTIFACT).read_bytes()).hexdigest() == report["artifact_sha256"]
    for name in ("validation", "retrospective"):
        assert report["evaluation"][name]["selected"]["rows"] > 10000
    events = load_events()
    assert not events.duplicated(["match_id", "team_id", "person_id"]).any()


def test_saved_selection_scores_reproduce_report():
    bundle = joblib.load(MODELS_DIR / ARTIFACT)
    report = json.loads((MODELS_DIR / "player_selection_report.json").read_text())
    rows, _, _ = build_rows(load_events(), cutoff="2026-07-01")
    for season, name in [(2024, "validation"), (2025, "retrospective")]:
        frame = rows[rows.season.eq(season)]
        actual = evaluate(frame, probabilities(bundle["selection"], frame))
        for metric in ["log_loss", "start_brier", "appearance_brier", "xi_recall"]:
            assert actual[metric] == pytest.approx(report["evaluation"][name]["selected"][metric], abs=1e-12)
        out = project(bundle, frame)
        valid = frame.minutes_played.notna()
        rmse = np.sqrt(np.mean((frame.loc[valid, "minutes_played"] - out.loc[valid, "pred_mins"]) ** 2))
        assert rmse == pytest.approx(report["evaluation"][name]["minutes_rmse"], abs=1e-12)
