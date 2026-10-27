"""Choose odds-Elo k and home advantage on seasons before every B2 development fold.

Inputs: data/phase_b/history.csv (seasons up to 2009/10 only).
Outputs: experiments/b2/results/b2-03-odds-elo-tuning.json (grid scores and the chosen setting),
written before the b2-03 spec is registered so the spec can freeze the choice.
Decisions: targets 2008/09 and 2009/10 (one-covariate logit trained from 2007/08, as elo_lr);
pooled log loss; Bet365 pre-closing coverage is reported, never imputed.
Run: python -m experiments.b2_tune_odds_elo
"""

import json

import numpy as np
import pandas as pd

from experiments.b2_candidates import b365_preclosing_probs, covariate_lr, odds_elo_covariate
from experiments.b2_harness import RESULT_DIR
from src.data_collection.historical_backfill import OUT_DIR
from src.models.benchmark import LABELS, log_loss_per_match

TARGETS = ["2008-2009", "2009-2010"]
GRID = {"k": [20, 40, 80, 120, 160], "home_advantage": [0, 20, 40, 65, 90]}  # widened after a home=40 edge hit on pre-dev data


def main():
    history = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    history = history[history.season <= TARGETS[-1]]
    coverage = b365_preclosing_probs(history).index.size / len(history)
    y = history.set_index("match_id").result_label.map(LABELS)
    rows = []
    for k in GRID["k"]:
        for home in GRID["home_advantage"]:
            forecast = covariate_lr(odds_elo_covariate(k, home))
            probs = pd.concat([forecast(history[history.season <= s], s) for s in TARGETS])
            loss = float(log_loss_per_match(probs.to_numpy(), y.loc[probs.index].to_numpy()).mean())
            rows.append({"k": k, "home_advantage": home, "log_loss": loss})
            print(f"k={k} home={home}: {loss:.5f}", flush=True)
    best = min(rows, key=lambda r: r["log_loss"])
    edge = best["k"] in (GRID["k"][0], GRID["k"][-1]) or best["home_advantage"] in (
        GRID["home_advantage"][0], GRID["home_advantage"][-1])
    out = {"targets": TARGETS, "grid": rows, "chosen": {"k": best["k"], "home_advantage": best["home_advantage"]},
           "chosen_at_grid_edge": edge, "b365_preclosing_coverage_through_2009_10": coverage}
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    (RESULT_DIR / "b2-03-odds-elo-tuning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "grid"}, indent=2))


if __name__ == "__main__":
    main()
