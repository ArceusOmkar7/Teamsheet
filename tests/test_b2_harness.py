"""Phase B2 harness and de-vig tests; the toy fixtures here are tests, never training data."""

import json
from itertools import permutations

import numpy as np
import pandas as pd
import pytest

from experiments import b2_harness as harness
from experiments.b2_candidates import FORECASTERS, elo_lr
from src.models.devig import devig
from src.models.phase_b_models import PROB_COLS

ODDS = np.array([[1.50, 4.20, 7.00], [2.60, 3.30, 2.90], [np.nan, 3.0, 3.0], [1.0, 3.0, 3.0]])


@pytest.mark.parametrize("method", ["proportional", "power", "shin"])
def test_devig_rows_sum_to_one_and_invalid_rows_stay_missing(method):
    p = devig(ODDS, method)
    assert np.allclose(p[:2].sum(axis=1), 1)
    assert np.isnan(p[2:]).all()


def test_power_and_shin_shift_probability_toward_the_favourite():
    prop, power, shin = (devig(ODDS[:1], m)[0] for m in ["proportional", "power", "shin"])
    assert power[0] > prop[0] and shin[0] > prop[0]
    assert power[2] < prop[2] and shin[2] < prop[2]


def test_shin_requires_a_margin_and_unknown_methods_fail():
    with pytest.raises(ValueError, match="margin"):
        devig([[2.0, 4.0, 4.0]], "shin")  # implied probabilities sum to exactly 1
    with pytest.raises(ValueError, match="Unknown"):
        devig(ODDS, "multiplicative")


def _toy_history(seasons=("2007-2008", "2008-2009", "2009-2010"), seed=0):
    rng = np.random.default_rng(seed)
    rows, start = [], pd.Timestamp("2007-08-01")
    for s, season in enumerate(seasons):
        for r, (home, away) in enumerate(permutations(["AAA", "BBB", "CCC", "DDD"], 2)):
            hg, ag = rng.poisson(1.5), rng.poisson(1.1)
            rows.append({"date": start + pd.Timedelta(days=365 * s + 7 * r), "season": season,
                         "home_team_id": home, "away_team_id": away, "home_goals": hg, "away_goals": ag,
                         "result_label": "H" if hg > ag else "A" if ag > hg else "D",
                         "match_id": f"{season}_{home}_{away}"})
    return pd.DataFrame(rows)


def test_leak_probe_passes_a_causal_forecaster(monkeypatch):
    monkeypatch.setitem(FORECASTERS, "elo_toy", elo_lr())
    probe = harness.leak_probe("elo_toy", _toy_history(), "2009-2010")
    assert probe["matches_checked"] == 6 and probe["max_change"] == 0


def test_leak_probe_catches_same_season_outcome_use(monkeypatch):
    def leaky(history, season):
        target = history[history.season == season].set_index("match_id")
        home_rate = (target.result_label == "H").mean()  # uses the whole season's results
        return pd.DataFrame([[home_rate, 0.0, 1 - home_rate]] * len(target), index=target.index, columns=PROB_COLS)

    monkeypatch.setitem(FORECASTERS, "leaky", leaky)
    with pytest.raises(ValueError, match="leak probe failed"):
        harness.leak_probe("leaky", _toy_history(), "2009-2010")


def test_candidates_must_cover_every_target_match():
    ids = pd.Index(["m1", "m2"])
    partial = pd.DataFrame([[0.5, 0.3, 0.2]], index=["m1"], columns=PROB_COLS)
    with pytest.raises(ValueError, match="covers 1/2"):
        harness.check_probabilities("cand", partial, ids, complete=True)
    assert len(harness.check_probabilities("ref", partial, ids, complete=False)) == 1


def test_spec_rejects_unregistered_forecasters_and_overlapping_retrospective(tmp_path, monkeypatch):
    monkeypatch.setattr(harness, "SPEC_DIR", tmp_path)
    base = {"id": "t", "title": "t", "registered_on": "2026-10-27", "hypothesis": "h", "decision_rule": "d",
            "candidates": ["elo_lr"], "references": ["b365_preclosing_shin"], "primary_metric": "log_loss",
            "development_seasons": ["2024-2025"], "retrospective_season": "2025-2026"}
    for change, message in [({"candidates": ["nope"]}, "Unregistered"),
                            ({"development_seasons": ["2025-2026"]}, "cannot also be"),
                            ({"allow_missing_inputs": ["b365_preclosing_shin"]}, "only name candidates"),
                            ({"extra_comparisons": [["elo_lr", "avg_closing_shin"]]}, "not scored")]:
        (tmp_path / "t.json").write_text(json.dumps(base | change), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            harness.load_spec("t", require_committed=False)


def test_score_matrix_matches_exact_poisson_and_inflates_only_draws():
    from experiments.b2_candidates import score_matrix_1x2
    from src.models.phase_b_models import outcome_probs
    home, away = np.array([1.6, 0.9, 2.8]), np.array([1.1, 1.4, 0.4])
    plain = score_matrix_1x2(home, away, 0.0, max_goals=15)
    exact = np.array([outcome_probs(h, a) for h, a in zip(home, away)])
    assert np.allclose(plain, exact, atol=1e-9)
    inflated = score_matrix_1x2(home, away, 0.1, max_goals=15)
    assert np.allclose(inflated.sum(axis=1), 1)
    assert (inflated[:, 1] > plain[:, 1]).all()
    # Home and away keep their ratio; only the draw share changes.
    assert np.allclose(inflated[:, 0] / inflated[:, 2], plain[:, 0] / plain[:, 2])
