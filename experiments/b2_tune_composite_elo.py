"""Choose the b2-18 combined-target Elo k on the season before every b2-18 development fold.

Inputs: data/phase_b/history.csv (seasons up to 2021/22 only), Football-Data shots on target and the frozen
FotMob extracts. Outputs: experiments/b2/results/b2-18-composite-elo-tuning.json, written before the b2-18
spec is registered so the spec can freeze the choice.
Decisions: as experiments/b2_tune_fotmob_elo.py: target 2021/22, one-covariate logit trained on 2020/21 (the
rating's warm-up). Home advantage is fixed at 0, the value every earlier target-driven Elo chose (odds, shots
on target, FotMob xG and xGOT), so only k is searched; the grid widens if k lands on an edge.
Run: python -m experiments.b2_tune_composite_elo
"""

import json

import pandas as pd

from experiments.b2_candidates import composite_elo_covariate, covariate_lr
from experiments.b2_fotmob import FIRST_SEASON
from experiments.b2_harness import RESULT_DIR
from src.data_collection.historical_backfill import OUT_DIR
from src.models.benchmark import LABELS, log_loss_per_match

TARGET = "2021-2022"
K_GRID = [20, 40, 80, 120, 160]
WIDER = {20: [5, 10], 160: [240, 320]}  # used only if the first grid picks an edge


def main():
    history = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    history = history[history.season <= TARGET]
    y = history.set_index("match_id").result_label.map(LABELS)
    rows = []

    def score(k):
        probs = covariate_lr(composite_elo_covariate(k, 0), FIRST_SEASON)(history, TARGET)
        loss = float(log_loss_per_match(probs.to_numpy(), y.loc[probs.index].to_numpy()).mean())
        rows.append({"k": k, "home_advantage": 0, "log_loss": loss})
        print(f"composite k={k}: {loss:.5f}", flush=True)

    for k in K_GRID:
        score(k)
    first = min(rows, key=lambda r: r["log_loss"])["k"]
    for k in WIDER.get(first, []):
        score(k)
    best = min(rows, key=lambda r: r["log_loss"])
    ks = sorted(r["k"] for r in rows)
    out = {"target": TARGET, "train_from": FIRST_SEASON, "grid": rows, "chosen": {"k": best["k"], "home_advantage": 0},
           "grid_widened": first in WIDER, "chosen_at_grid_edge": best["k"] in (ks[0], ks[-1])}
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    (RESULT_DIR / "b2-18-composite-elo-tuning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "grid"}, indent=2))


if __name__ == "__main__":
    main()
