"""Choose xG-Elo settings before the b2-05 development folds.

Inputs: data/phase_b/history.csv (seasons up to 2016/17 only).
Outputs: experiments/b2/results/b2-05-xg-elo-tuning.json, written before the b2-05 spec is
registered so the spec can freeze the choice.
Decisions: xG exists from 2014/15 (warm-up); the one-covariate logit trains from 2015/16, so the
only tuning target is 2016/17. Tuning home advantage on that target improved log loss
monotonically up to 400 Elo points (recorded below): with one noisy season the criterion rewards
an extreme value that changes what the rating measures. Home advantage is therefore set from data,
not tuned: 400 log10(s / (1 - s)) where s is the mean xG-implied home expected score over
2014/15-2015/16. Only k is tuned.
Run: python -m experiments.b2_tune_xg_elo
"""

import json

import numpy as np
import pandas as pd

from experiments.b2_candidates import XG_TRAIN_FROM, covariate_lr, xg_elo_covariate
from experiments.b2_harness import RESULT_DIR
from src.data_collection.historical_backfill import OUT_DIR
from src.models.benchmark import LABELS, log_loss_per_match
from src.models.ratings import xg_expected_score

TARGET = "2016-2017"
HOME_ESTIMATION_SEASONS = ["2014-2015", "2015-2016"]
K_GRID = [5, 10, 20, 40, 80]
# Earlier home-advantage grid (k=20), kept for the record: log loss fell monotonically with home.
HOME_GRID_RECORD = {"90": 0.94941, "150": 0.94867, "200": 0.94810, "300": 0.94704, "400": 0.94620}


def main():
    history = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    history = history[history.season <= TARGET]
    warm = history[history.season.isin(HOME_ESTIMATION_SEASONS)].dropna(subset=["home_xg", "away_xg"])
    s = float(np.mean([xg_expected_score(h, a) for h, a in zip(warm.home_xg, warm.away_xg)]))
    home = round(400 * np.log10(s / (1 - s)), 1)
    y = history.set_index("match_id").result_label.map(LABELS)
    rows = []
    for k in K_GRID:
        probs = covariate_lr(xg_elo_covariate(k, home), XG_TRAIN_FROM)(history, TARGET)
        loss = float(log_loss_per_match(probs.to_numpy(), y.loc[probs.index].to_numpy()).mean())
        rows.append({"k": k, "home_advantage": home, "log_loss": loss})
        print(f"k={k} home={home}: {loss:.5f}", flush=True)
    best = min(rows, key=lambda r: r["log_loss"])
    out = {"target": TARGET, "train_from": XG_TRAIN_FROM, "home_expected_score": s,
           "home_advantage_from_data": home, "home_estimation_matches": len(warm), "k_grid": rows,
           "chosen": {"k": best["k"], "home_advantage": home},
           "chosen_k_at_grid_edge": best["k"] in (K_GRID[0], K_GRID[-1]),
           "home_grid_record_k20_monotone": HOME_GRID_RECORD}
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    (RESULT_DIR / "b2-05-xg-elo-tuning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("k_grid", "home_grid_record_k20_monotone")}, indent=2))


if __name__ == "__main__":
    main()
