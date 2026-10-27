"""Feasibility costs for the b2-06 learners: one refit on 2020/21-2023/24 and forecast of 2024/25.

Inputs: experiments/b2_learners.py, data/phase_b/history.csv, data/processed/match_features.csv.
Outputs: experiments/b2/results/<spec>-cost.json with warm wall-clock seconds (after one untimed
         call that loads weights), peak CUDA memory and the device. No forecast is scored here.
Run: python -m experiments.b2_learner_cost b2-06-learners gbdt_ensemble tabpfn_v2 tabm
"""

import argparse
from datetime import datetime, timezone
import json
import time

import pandas as pd
import torch

from experiments.b2_harness import RESULT_DIR
from experiments.b2_learners import DEVICE, LEARNERS, learner
from src.data_collection.historical_backfill import OUT_DIR


def cost(name: str, history: pd.DataFrame, season: str = "2024-2025") -> dict:
    forecast = learner(LEARNERS[name])
    forecast(history, season)  # untimed: downloads/loads weights, warms CUDA
    if torch.cuda.is_available():
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    forecast(history, season)
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    peak = torch.cuda.max_memory_allocated() / 2**20 if torch.cuda.is_available() else None
    return {"seconds": round(time.perf_counter() - start, 2), "peak_cuda_mib": None if peak is None else round(peak, 1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spec_id")
    parser.add_argument("learners", nargs="+", choices=sorted(LEARNERS))
    args = parser.parse_args()
    history = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    history = history[history.season <= "2024-2025"]
    payload = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "device": DEVICE,
               "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
               "fit": "train 2020/21-2023/24 (1,520 matches), forecast 2024/25 (380)",
               "learners": {name: cost(name, history) for name in args.learners}}
    path = RESULT_DIR / f"{args.spec_id}-cost.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
