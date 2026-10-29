"""Pre-registered walk-forward harness for Phase B2 experiments.

Inputs: experiments/b2/preregistered/<id>.json (committed before any run), data/phase_b/history.csv,
        forecasters from experiments/b2_candidates.py.
Outputs: experiments/b2/results/<id>_<stage>.json and .md (per-season and pooled log loss/RPS,
         coverage, paired calendar-week bootstrap CIs, provenance hashes); per-match forecasts in
         data/phase_b/b2/<id>_<stage>.csv.
Decisions:
  - The spec must be tracked by git and unmodified, so its registration provably precedes results.
  - Expanding folds: each development season is forecast by models given only seasons up to and
    including it; forecasters themselves must use a match's outcome only for later dates.
  - Leak probe: outcomes and closing odds from mid-season onward are overwritten in memory with two
    opposite extremes; earlier forecasts must not change. A failure aborts the run.
  - The retrospective season (2025/26, already inspected by earlier audits) runs only after the
    development stage for the same spec, code and data hashes; it never selects or tunes anything.
  - Candidates must cover every target match unless the spec lists them in allow_missing_inputs;
    references may skip matches. Missing odds are never imputed; comparisons use the paired
    intersection, with coverage reported.
Run: python -m experiments.b2_harness <id> [--stage development|retrospective]
"""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess

import numpy as np
import pandas as pd

from experiments.b2_candidates import FORECASTERS
from experiments.b2_match_stats import e0_files
from experiments.b2_fotmob import FOTMOB_NPXG_PATH, FOTMOB_XG_PATH
from experiments.b2_fotmob_context import CONTEXT_PATH
from experiments.run_phase_b import paired_week_bootstrap
from src.data_collection.historical_backfill import OUT_DIR
from src.data_collection.transfermarkt_fetcher import RAW_TM_DIR
from src.models.benchmark import LABELS, log_loss_per_match, rps_per_match
from src.models.phase_b_models import PROB_COLS
from src.utils.config import BASE_DIR, PROCESSED_DIR

B2_DIR = BASE_DIR / "experiments" / "b2"
SPEC_DIR = B2_DIR / "preregistered"
RESULT_DIR = B2_DIR / "results"
PREDICTION_DIR = OUT_DIR / "b2"  # per-match forecasts are large; data/ is gitignored
CODE_FILES = ["experiments/b2_harness.py", "experiments/b2_candidates.py", "experiments/run_phase_b.py",
              "experiments/b2_markets.py", "src/models/ah_market.py", "src/models/ratings.py",
              "src/models/market_stack.py", "src/features/squad_value.py",
              "src/models/devig.py", "src/models/phase_b_models.py", "src/models/benchmark.py",
              "experiments/b2_learners.py", "experiments/run_phase5d.py", "experiments/run_phase5c.py",
              "src/models/splits.py", "experiments/b2_context.py", "src/models/score_model.py",
              "experiments/b2_context_checks.py", "experiments/b2_players.py", "experiments/b2_autoencoder.py",
              "experiments/b2_tabnet.py", "experiments/b2_match_stats.py", "experiments/b2_fotmob.py",
              "experiments/b2_fotmob_context.py"]
DATA_FILES = {"history_sha256": OUT_DIR / "history.csv", "markets_sha256": OUT_DIR / "b2" / "markets.csv",
              **{f"{name}_sha256": RAW_TM_DIR / f"{name}.csv" for name in
                 ["tm_club_seasons", "tm_squads", "tm_market_values", "tm_transfers"]},
              "match_features_sha256": PROCESSED_DIR / "match_features.csv",
              "fotmob_xg_sha256": FOTMOB_XG_PATH, "fotmob_npxg_sha256": FOTMOB_NPXG_PATH,
              "fotmob_context_sha256": CONTEXT_PATH,
              **{f"football_data_{path.stem}_sha256": path for path in e0_files()}}
REQUIRED_SPEC_KEYS = {"id", "title", "registered_on", "hypothesis", "candidates", "references",
                      "development_seasons", "retrospective_season", "primary_metric", "decision_rule"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def code_hash() -> str:
    return sha256_bytes("".join(sha256_bytes((BASE_DIR / p).read_bytes()) for p in CODE_FILES).encode())


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=BASE_DIR, check=True, capture_output=True, text=True).stdout.strip()


def load_spec(spec_id: str, require_committed: bool = True) -> dict:
    """Reads a spec and proves it was committed, unchanged, before this run."""
    path = SPEC_DIR / f"{spec_id}.json"
    spec = json.loads(path.read_text(encoding="utf-8"))
    missing = REQUIRED_SPEC_KEYS - set(spec)
    if missing or spec["id"] != spec_id:
        raise ValueError(f"Invalid spec {spec_id}: missing {sorted(missing)} or id mismatch")
    unknown = [n for n in spec["candidates"] + spec["references"] if n not in FORECASTERS]
    if unknown:
        raise ValueError(f"Unregistered forecasters: {unknown}")
    scored = set(spec["candidates"]) | set(spec["references"])
    unscored = sorted({n for pair in spec.get("extra_comparisons", []) for n in pair} - scored)
    if unscored:
        raise ValueError(f"extra_comparisons name forecasters that are not scored: {unscored}")
    if not set(spec.get("allow_missing_inputs", [])) <= set(spec["candidates"]):
        raise ValueError("allow_missing_inputs may only name candidates")
    if spec["retrospective_season"] in spec["development_seasons"]:
        raise ValueError("Retrospective season cannot also be a development season")
    rel = path.relative_to(BASE_DIR).as_posix()
    if require_committed:
        if not _git("ls-files", rel) or _git("status", "--porcelain", "--", rel):
            raise ValueError(f"{rel} must be committed and unmodified before running (pre-registration)")
        spec["_registered_commit"] = _git("log", "--diff-filter=A", "--format=%H", "--", rel).splitlines()[-1]
    spec["_spec_sha256"] = sha256_bytes(path.read_bytes())
    return spec


def check_probabilities(name: str, probs: pd.DataFrame, target_ids: pd.Index, complete: bool) -> pd.DataFrame:
    probs = probs[PROB_COLS]
    if not probs.index.isin(target_ids).all() or probs.index.duplicated().any():
        raise ValueError(f"{name}: forecasts outside the target season or duplicated")
    if complete and len(probs) != len(target_ids):
        raise ValueError(f"{name}: candidate covers {len(probs)}/{len(target_ids)} target matches")
    values = probs.to_numpy()
    if not np.isfinite(values).all() or (values < 0).any() or not np.allclose(values.sum(axis=1), 1):
        raise ValueError(f"{name}: invalid probabilities")
    return probs


def _overwrite_outcomes(history: pd.DataFrame, rows: pd.Index, home_win: bool) -> pd.DataFrame:
    """All rows become 3-0 home (or 0-3 away) wins with matching xG and closing odds."""
    out = history.copy()
    win, lose = (3, 0) if home_win else (0, 3)
    values = {"home_goals": win, "away_goals": lose, "result_label": "H" if home_win else "A",
              "home_xg": float(win), "away_xg": float(lose)}
    for prefix in ["B365C", "AvgC"]:
        values |= {prefix + "H": 1.1 if home_win else 15.0, prefix + "D": 9.0, prefix + "A": 15.0 if home_win else 1.1}
    for col, value in values.items():
        if col in out:
            out.loc[rows, col] = value
    return out


def leak_probe(name: str, history: pd.DataFrame, season: str) -> dict:
    """Overwrites outcomes from mid-season onward with two opposite extremes (not a permutation,
    which would keep season aggregates); forecasts before the cutoff must not change."""
    target = history[history.season == season]
    cutoff = target.date.sort_values().iloc[len(target) // 2]
    later = history.index[(history.season == season) & (history.date >= cutoff)]
    before_ids = target.loc[target.date < cutoff, "match_id"]
    base = FORECASTERS[name](history, season).reindex(before_ids).to_numpy()
    max_change = 0.0
    for home_win in [True, False]:
        probe = FORECASTERS[name](_overwrite_outcomes(history, later, home_win), season).reindex(before_ids).to_numpy()
        max_change = max(max_change, float(np.nanmax(np.abs(base - probe))))
        if not np.allclose(base, probe, equal_nan=True, atol=1e-12):
            raise ValueError(f"{name}: leak probe failed at {season} (max change {max_change:.3g})")
    return {"season": season, "cutoff": str(cutoff.date()), "matches_checked": len(before_ids), "max_change": max_change}


def score(probs: pd.DataFrame, y: pd.Series) -> dict:
    values, labels = probs[PROB_COLS].to_numpy(), y.loc[probs.index].map(LABELS).to_numpy()
    return {"n": len(probs), "log_loss": float(log_loss_per_match(values, labels).mean()),
            "rps": float(rps_per_match(values, labels).mean())}


def run(spec: dict, stage: str, history: pd.DataFrame) -> dict:
    retrospective = spec["retrospective_season"]
    seasons = spec["development_seasons"] if stage == "development" else [retrospective]
    if stage == "development":
        history = history[history.season < retrospective]
    else:
        dev = json.loads((RESULT_DIR / f"{spec['id']}_development.json").read_text(encoding="utf-8"))
        for key in ["spec_sha256", "code_sha256", *DATA_FILES]:
            if dev["provenance"][key] != current_provenance(spec)[key]:
                raise ValueError(f"{key} changed since the development stage; rerun development first")
    y = history.set_index("match_id").result_label
    names = spec["candidates"] + spec["references"]
    forecasts = {name: [] for name in names}
    for season in seasons:
        visible = history[history.season <= season]
        target_ids = pd.Index(visible.loc[visible.season == season, "match_id"])
        if len(target_ids) != 380:
            raise ValueError(f"{season}: expected 380 matches, found {len(target_ids)}")
        for name in names:
            probs = FORECASTERS[name](visible, season)
            complete = name in spec["candidates"] and name not in spec.get("allow_missing_inputs", [])
            forecasts[name].append(check_probabilities(name, probs, target_ids, complete))
        print(f"{stage} {season}: {len(names)} forecasters scored", flush=True)
    forecasts = {name: pd.concat(parts) for name, parts in forecasts.items()}

    probes = {}
    if spec.get("leak_probe", True) and stage == "development":
        visible = history[history.season <= seasons[-1]]
        probes = {name: leak_probe(name, visible, seasons[-1]) for name in spec["candidates"]}

    season_of = history.set_index("match_id").season
    results = {}
    for name, probs in forecasts.items():
        per_season = {s: score(p, y) for s, p in probs.groupby(season_of.loc[probs.index])}
        results[name] = {"pooled": score(probs, y), "by_season": per_season}
    comparisons = [{"model": c, "reference": r, **paired_week_bootstrap(history, forecasts[c], forecasts[r])}
                   for c in spec["candidates"] for r in spec["references"]]
    for a, b in spec.get("extra_comparisons", []):
        comparisons.append({"model": a, "reference": b, **paired_week_bootstrap(history, forecasts[a], forecasts[b])})
    return {"spec": {k: v for k, v in spec.items() if not k.startswith("_")}, "stage": stage,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(), "provenance": current_provenance(spec),
            "results": results, "comparisons": comparisons, "leak_probes": probes,
            "predictions": pd.concat([p.assign(model=n) for n, p in forecasts.items()])}


def current_provenance(spec: dict) -> dict:
    return {"spec_sha256": spec["_spec_sha256"], "registered_commit": spec.get("_registered_commit"),
            "code_sha256": code_hash(),
            **{key: sha256_bytes(path.read_bytes()) if path.exists() else None for key, path in DATA_FILES.items()},
            "environment": {p: importlib.metadata.version(p) for p in ["numpy", "pandas", "scipy", "scikit-learn", "torch",
                                                                 "catboost", "xgboost", "lightgbm", "tabpfn", "tabm", "pytorch-tabnet"]}}


def to_markdown(result: dict) -> str:
    spec = result["spec"]
    lines = [f"# {spec['id']}: {spec['title']} ({result['stage']})", "",
             f"Generated {result['generated_at_utc']} by `python -m experiments.b2_harness {spec['id']} "
             f"--stage {result['stage']}`. Registered {spec['registered_on']} in commit "
             f"`{(result['provenance']['registered_commit'] or 'uncommitted')[:10]}`.", "",
             f"**Hypothesis.** {spec['hypothesis']}", "", f"**Decision rule.** {spec['decision_rule']}", "",
             "Lower is better. Pooled over the stage's seasons; n differs where odds are missing.", "",
             "| Forecaster | n | Log loss | RPS |", "|---|---:|---:|---:|"]
    for name, row in result["results"].items():
        p = row["pooled"]
        lines.append(f"| {name} | {p['n']} | {p['log_loss']:.4f} | {p['rps']:.4f} |")
    lines += ["", "Paired differences (model minus reference; negative favours the model), "
              "2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.", "",
              "| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |", "|---|---|---:|---|---|"]
    for c in result["comparisons"]:
        ll, rps = c["log_loss"], c["rps"]
        lines.append(f"| {c['model']} | {c['reference']} | {c['n']} | {ll['difference']:+.4f} "
                     f"[{ll['ci95'][0]:+.4f}, {ll['ci95'][1]:+.4f}] | {rps['difference']:+.4f} "
                     f"[{rps['ci95'][0]:+.4f}, {rps['ci95'][1]:+.4f}] |")
    if result["leak_probes"]:
        lines += ["", "Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):", ""]
        lines += [f"- {n}: {p['season']} cutoff {p['cutoff']}, {p['matches_checked']} forecasts, "
                  f"max change {p['max_change']:.1e}" for n, p in result["leak_probes"].items()]
    lines += ["", "Per-season scores, full-precision values and provenance hashes are in the JSON file "
              "next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).", ""]
    return "\n".join(lines)


def write(result: dict) -> Path:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)
    stem = RESULT_DIR / f"{result['spec']['id']}_{result['stage']}"
    result["predictions"].reset_index().to_csv(PREDICTION_DIR / f"{stem.name}.csv", index=False)
    payload = {k: v for k, v in result.items() if k != "predictions"}
    stem.with_suffix(".json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    stem.with_suffix(".md").write_text(to_markdown(result), encoding="utf-8")
    return stem


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spec_id")
    parser.add_argument("--stage", choices=["development", "retrospective"], default="development")
    args = parser.parse_args()
    loaded = load_spec(args.spec_id)
    data = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    out = write(run(loaded, args.stage, data))
    print(out.with_suffix(".md").read_text(encoding="utf-8"))
