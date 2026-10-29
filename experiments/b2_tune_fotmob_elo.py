"""Choose the FotMob xG and xGOT Elo k and home advantage on the season before every b2-17 development fold.

Inputs: data/phase_b/history.csv (seasons up to 2021/22 only) and data/phase_b/b2/fotmob_xg.csv.
Outputs: experiments/b2/results/b2-17-fotmob-elo-tuning.json (grid scores and the chosen settings),
written before the b2-17 spec is registered so the spec can freeze the choice.
Decisions: as experiments/b2_tune_sot_elo.py (one-covariate logit, pooled log loss, the same grid), but
FotMob xG starts in 2020/21, so the only possible target is 2021/22 with the logit trained on 2020/21
(the rating's warm-up season). The grid widens only if the choice hits an edge.
Run: python -m experiments.b2_tune_fotmob_elo
"""

import json

import pandas as pd

from experiments.b2_candidates import covariate_lr
from experiments.b2_fotmob import FIRST_SEASON, fotmob_elo_covariate
from experiments.b2_harness import RESULT_DIR
from src.data_collection.historical_backfill import OUT_DIR
from src.models.benchmark import LABELS, log_loss_per_match

TARGET = "2021-2022"
GRID = {"k": [20, 40, 80, 120, 160], "home_advantage": [0, 20, 40, 65, 90]}
LOWER_K = [5, 10]  # added when the first grid picks k at its lower edge (it did for xGOT: k=20)


def main():
    history = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    history = history[history.season <= TARGET]
    y = history.set_index("match_id").result_label.map(LABELS)
    out = {"target": TARGET, "train_from": FIRST_SEASON}
    for kind in ["xg", "xgot"]:
        rows = []

        def score(k, home):
            probs = covariate_lr(fotmob_elo_covariate(kind, k, home), FIRST_SEASON)(history, TARGET)
            loss = float(log_loss_per_match(probs.to_numpy(), y.loc[probs.index].to_numpy()).mean())
            rows.append({"k": k, "home_advantage": home, "log_loss": loss})
            print(f"{kind} k={k} home={home}: {loss:.5f}", flush=True)

        for k in GRID["k"]:
            for home in GRID["home_advantage"]:
                score(k, home)
        widened = min(rows, key=lambda r: r["log_loss"])["k"] == GRID["k"][0]
        if widened:
            for k in LOWER_K:
                for home in GRID["home_advantage"]:
                    score(k, home)
        best = min(rows, key=lambda r: r["log_loss"])
        ks = sorted({r["k"] for r in rows})
        edge = best["k"] in (ks[0], ks[-1]) or best["home_advantage"] in (
            GRID["home_advantage"][0], GRID["home_advantage"][-1])
        out[kind] = {"grid": rows, "chosen": {"k": best["k"], "home_advantage": best["home_advantage"]},
                     "k_grid_widened_down": widened, "chosen_at_grid_edge": edge}
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    (RESULT_DIR / "b2-17-fotmob-elo-tuning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "grid"})
                      for k, v in out.items()}, indent=2))


if __name__ == "__main__":
    main()
