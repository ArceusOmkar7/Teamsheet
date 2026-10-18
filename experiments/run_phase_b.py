"""Run the reproducible Phase B model comparison without changing production.

Inputs: data/phase_b/history.csv + provenance.json, current production artifacts.
Outputs: frozen data/phase_b/selection.json, per-match predictions, JSON/Markdown report.
Decisions: tune on 2022/23-2024/25 expanding folds ONLY; freeze before the previously
inspected 2025/26 retrospective check. Weekly team strengths use strictly earlier dates;
classifier coefficients stay fixed through each forecast season. Closing odds are never inputs.
Run: python -m experiments.run_phase_b [--stage validation|evaluate|all]
"""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data_collection.historical_backfill import OUT_DIR
from src.models.benchmark import LABELS, brier_per_match, log_loss_per_match, rps_per_match, summarize
from src.models.phase_b_models import (
    MarketResidual, OrdinalLogit, PROB_COLS, elo_features, strength_forecasts,
)
from src.utils.config import BASE_DIR, PROCESSED_DIR

FOLDS = ["2022-2023", "2023-2024", "2024-2025"]
HOLDOUT = "2025-2026"
XI_GRID = [0.001, 0.004, 0.008]
FEATURES = ["elo_diff", "goal_log_home", "goal_log_away", "xg_log_home", "xg_log_away",
            "xg_home_attack", "xg_away_attack", "xg_home_defence", "xg_away_defence", "home_advantage"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def code_hash():
    sources = [Path(__file__), BASE_DIR / "src/models/phase_b_models.py",
               BASE_DIR / "src/data_collection/historical_backfill.py"]
    return hashlib.sha256("".join(sha256(p) for p in sources).encode()).hexdigest()


def market_probabilities(frame, closing=False, average=False):
    prefix = "Avg" if average else "B365"
    suffix = "C" if closing else ""
    values = frame[[prefix + suffix + side for side in "HDA"]].to_numpy(dtype=float)
    valid = np.isfinite(values).all(axis=1) & (values > 1).all(axis=1)
    inv = 1 / values[valid]
    return pd.DataFrame(inv / inv.sum(axis=1, keepdims=True), index=frame.index[valid], columns=PROB_COLS)


def cached_strengths(matches, ids, xi=0.004, use_xg=False, dc=False):
    config = {"history": sha256(OUT_DIR / "history.csv"), "code": sha256(BASE_DIR / "src/models/phase_b_models.py"),
              "ids": sorted(ids), "xi": xi, "xg": use_xg, "dc": dc}
    key = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:24]
    cache = OUT_DIR / "cache"
    cache.mkdir(exist_ok=True)
    path = cache / f"strengths_{key}.csv"
    if path.exists():
        result = pd.read_csv(path, index_col="match_id", parse_dates=["fit_as_of", "last_training_date"])
    else:
        print(f"Fitting weekly {'xG' if use_xg else 'goal'} {'DC' if dc else 'Poisson'}: xi={xi}, n={len(ids)}", flush=True)
        result = strength_forecasts(matches, ids, xi, use_xg=use_xg, dc=dc)
        result.to_csv(path)
    if set(result.index) != set(ids) or not (result.last_training_date < result.fit_as_of).all():
        raise ValueError("Incomplete/non-causal strength cache")
    return result


def feature_matrix(elo, goal, xg):
    """Ten derived pre-match features, no outcome/odds or missing-value substitution."""
    out = pd.DataFrame(index=xg.index)
    out["elo_diff"] = elo.reindex(out.index).elo_diff
    out[["goal_log_home", "goal_log_away"]] = goal.reindex(out.index)[["log_home_rate", "log_away_rate"]].to_numpy()
    out[["xg_log_home", "xg_log_away"]] = xg[["log_home_rate", "log_away_rate"]].to_numpy()
    for col in ["home_attack", "away_attack", "home_defence", "away_defence"]:
        out["xg_" + col] = xg[col]
    out["home_advantage"] = xg.home_advantage
    if not np.isfinite(out[FEATURES].to_numpy()).all():
        raise ValueError("Missing or invalid model feature; no silent fill allowed")
    return out[FEATURES]


def classifier_predictions(matches, features, seasons, kind, parameter, min_season):
    """Fit before each target season; transforms are fit exclusively on its training rows."""
    observed = matches.set_index("match_id")
    outputs = []
    markets = market_probabilities(observed)
    for season in seasons:
        train_ids = observed.index[(observed.season < season) & (observed.season >= min_season)].intersection(features.index)
        target_ids = observed.index[observed.season == season].intersection(features.index)
        if len(target_ids) != 380 or not len(train_ids):
            raise ValueError(f"Incomplete {kind} split at {season}: {len(train_ids)}/{len(target_ids)}")
        if observed.loc[train_ids, "date"].max() >= observed.loc[target_ids, "date"].min():
            raise ValueError("Classifier chronology violation")
        x, xt = features.loc[train_ids].to_numpy(), features.loc[target_ids].to_numpy()
        y = observed.loc[train_ids, "result_label"].map(LABELS).to_numpy()
        if kind == "elo":
            model = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
            model.fit(x, y)
            p = model.predict_proba(xt)
        elif kind == "ordinal":
            p = OrdinalLogit(parameter).fit(x, y).predict_proba(xt)
        elif kind == "residual":
            if not set(train_ids).issubset(markets.index) or not set(target_ids).issubset(markets.index):
                raise ValueError("Missing pre-closing odds for residual model; cannot impute")
            model = MarketResidual(parameter).fit(x, y, markets.loc[train_ids].to_numpy())
            p = model.predict_proba(xt, markets.loc[target_ids].to_numpy())
        else:
            raise ValueError(kind)
        outputs.append(pd.DataFrame(p, index=target_ids, columns=PROB_COLS))
    return pd.concat(outputs)


def raw_log_loss(matches, probs):
    y = matches.set_index("match_id").loc[probs.index, "result_label"].map(LABELS).to_numpy()
    return float(log_loss_per_match(probs[PROB_COLS].to_numpy(), y).mean())


def validate(matches):
    """Candidate selection has no access to holdout rows."""
    if not (matches.season < HOLDOUT).all():
        raise ValueError("Holdout passed into selection")
    ledger, selected = [], {}
    validation_ids = matches.loc[matches.season.isin(FOLDS), "match_id"]

    def choose(family, options):
        scores = []
        for config, probs in options:
            score = raw_log_loss(matches, probs)
            per_fold = {}
            for season in FOLDS:
                ids = matches.loc[matches.season == season, "match_id"]
                if len(probs.index.intersection(ids)) != 380:
                    raise ValueError(f"Incomplete validation coverage for {family}")
                per_fold[season] = raw_log_loss(matches, probs.loc[ids])
            row = {"family": family, "config": config, "n": len(probs), "log_loss": score, "by_season": per_fold}
            ledger.append(row)
            scores.append(row)
            print(f"CV {family} {config}: {score:.6f}", flush=True)
        best = min(scores, key=lambda r: r["log_loss"])
        selected[family] = best
        return best["config"]

    for family, since in [("Elo expanded history", "2005-2006"), ("Elo 2020 history", "2020-2021")]:
        source = matches[matches.season >= since]

        def options():
            for k in [10, 20, 40]:
                for home in [40, 65, 90]:
                    feats = elo_features(source, k, home)
                    p = classifier_predictions(matches, feats, FOLDS, "elo", None,
                                               "2007-2008" if since == "2005-2006" else "2021-2022")
                    yield {"k": k, "home_advantage": home}, p

        choose(family, options())
    for family, use_xg, dc in [("Poisson", False, False), ("Dixon-Coles", False, True), ("Opponent-adjusted xG Poisson", True, False)]:
        choose(family, (({"xi": xi}, cached_strengths(matches, validation_ids, xi, use_xg, dc)[PROB_COLS]) for xi in XI_GRID))
    train_feature_ids = matches.loc[matches.season >= "2016-2017", "match_id"]
    goal = cached_strengths(matches, train_feature_ids)
    xg = cached_strengths(matches, train_feature_ids, use_xg=True)
    config = selected["Elo expanded history"]["config"]
    feats = feature_matrix(elo_features(matches, **config), goal, xg)
    for family, kind, grid in [("Ordinal logit (10 features)", "ordinal", [0.1, 1.0, 10.0]),
                               ("Market residual (pre-closing)", "residual", [10.0, 100.0, 1000.0])]:
        choose(family, (({"penalty": value}, classifier_predictions(matches, feats, FOLDS, kind, value, "2016-2017")) for value in grid))
    # Pure market is a genuine zero-correction option; no need to fabricate a residual edge.
    market_cv = market_probabilities(matches.set_index("match_id").loc[validation_ids])
    choose("Bet365 pre-closing", [({}, market_cv)])
    standalone = [r for name, r in selected.items() if "Market" not in name and "Bet365" not in name]
    result = {"selected_at_utc": datetime.now(timezone.utc).isoformat(), "history_sha256": sha256(OUT_DIR / "history.csv"),
              "code_sha256": code_hash(), "folds": FOLDS, "retrospective_season": HOLDOUT,
              "selected": selected, "candidate_ledger": ledger, "features": FEATURES,
              "validation_winner_standalone": min(standalone, key=lambda r: r["log_loss"])["family"],
              "caution": "2025/26 was inspected before Phase B; it is not a fresh confirmatory holdout."}
    (OUT_DIR / "selection.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    # Persist pre-holdout feature artifacts to avoid recomputing them during evaluation.
    feats.to_csv(OUT_DIR / "development_features.csv")
    print("Selection frozen before retrospective evaluation.", flush=True)
    return result


def paired_week_bootstrap(matches, model, reference):
    """Paired calendar-week block bootstrap; resample weeks to retain within-week dependence."""
    ids = model.index.intersection(reference.index)
    observed = matches.set_index("match_id").loc[ids]
    y = observed.result_label.map(LABELS).to_numpy()
    weeks = observed.date.dt.to_period("W").astype(str).to_numpy()
    out = {"n": len(ids), "unit": "calendar_week", "resamples": 2000}
    for key, metric in [("log_loss", log_loss_per_match), ("rps", rps_per_match)]:
        differences = metric(model.loc[ids, PROB_COLS].to_numpy(), y) - metric(reference.loc[ids, PROB_COLS].to_numpy(), y)
        grouped = pd.DataFrame({"week": weeks, "diff": differences}).groupby("week").agg(total=("diff", "sum"), n=("diff", "size"))
        rng = np.random.default_rng(0)
        counts = rng.multinomial(len(grouped), np.full(len(grouped), 1 / len(grouped)), size=2000)
        samples = (counts @ grouped.total.to_numpy()) / (counts @ grouped.n.to_numpy())
        out[key] = {"difference": float(differences.mean()), "ci95": np.quantile(samples, [.025, .975]).tolist()}
    return out


def evaluate(matches, selection):
    """Evaluate frozen configurations; never select a winner using these scores."""
    if selection["history_sha256"] != sha256(OUT_DIR / "history.csv") or selection["code_sha256"] != code_hash():
        raise ValueError("Selection provenance changed; run validation before evaluating")
    test = matches[matches.season == HOLDOUT].set_index("match_id")
    configs, forecasts = selection["selected"], {}
    for family in ["Elo expanded history", "Elo 2020 history"]:
        since = "2005-2006" if family == "Elo expanded history" else "2020-2021"
        feats = elo_features(matches[matches.season >= since], **configs[family]["config"])
        forecasts[family] = classifier_predictions(matches, feats, [HOLDOUT], "elo", None,
                                                  "2007-2008" if since == "2005-2006" else "2021-2022")
    for family, use_xg, dc in [("Poisson", False, False), ("Dixon-Coles", False, True), ("Opponent-adjusted xG Poisson", True, False)]:
        forecasts[family] = cached_strengths(matches, test.index, **configs[family]["config"], use_xg=use_xg, dc=dc)[PROB_COLS]
    goal = cached_strengths(matches, test.index)
    xg = cached_strengths(matches, test.index, use_xg=True)
    hold_features = feature_matrix(elo_features(matches, **configs["Elo expanded history"]["config"]), goal, xg)
    feats = pd.concat([pd.read_csv(OUT_DIR / "development_features.csv", index_col="match_id"), hold_features])
    for family, kind in [("Ordinal logit (10 features)", "ordinal"), ("Market residual (pre-closing)", "residual")]:
        forecasts[family] = classifier_predictions(matches, feats, [HOLDOUT], kind, configs[family]["config"]["penalty"], "2016-2017")
    for family, closing, average in [("Bet365 pre-closing", False, False), ("Bet365 closing", True, False),
                                     ("Market average closing", True, True)]:
        forecasts[family] = market_probabilities(test, closing, average)
    # Existing production model is a fixed reference, never retuned in this experiment.
    production_matches = pd.read_csv(PROCESSED_DIR / "matches.csv").set_index("match_id").loc[test.index]
    for col in ["home_goals", "away_goals", "home_team_id", "away_team_id"]:
        if not np.array_equal(production_matches[col].to_numpy(), test[col].to_numpy()):
            raise ValueError(f"Production comparison source mismatch: {col}")
    from src.models.ensemble import ProductionEnsemble
    ensemble = ProductionEnsemble()
    mf = pd.read_csv(PROCESSED_DIR / "match_features.csv").set_index("match_id").loc[test.index]
    forecasts["Existing production ensemble"] = pd.DataFrame(ensemble.predict_proba(mf[ensemble.feature_names]), index=test.index, columns=PROB_COLS)
    components = ["Existing CatBoost (uncalibrated)", "Existing XGBoost (uncalibrated)",
                  "Existing LightGBM (uncalibrated)", "Existing MatchOrdinalNet (uncalibrated)"]
    for name, probs in zip(components, ensemble.predict_base_probabilities(mf[ensemble.feature_names])):
        forecasts[name] = pd.DataFrame(probs, index=test.index, columns=PROB_COLS)
    y = test.result_label.map(LABELS)
    rows = {}
    predictions = []
    for family, probs in forecasts.items():
        if not np.isfinite(probs.to_numpy()).all() or (probs.to_numpy() < 0).any() or not np.allclose(probs.sum(axis=1), 1):
            raise ValueError(f"Invalid predictions: {family}")
        rows[family] = summarize(probs.loc[:, PROB_COLS].to_numpy(), y.loc[probs.index].to_numpy())
        for metric, fn in [("log_loss", log_loss_per_match), ("rps", rps_per_match), ("brier", brier_per_match)]:
            rows[family][metric] = float(fn(probs[PROB_COLS].to_numpy(), y.loc[probs.index].to_numpy()).mean())
        predictions.append(probs.assign(model=family).reset_index())
    winner = selection["validation_winner_standalone"]
    pairs = [(winner, "Existing production ensemble"), (winner, "Bet365 pre-closing"),
             (winner, "Market average closing"), ("Market residual (pre-closing)", "Bet365 pre-closing"),
             ("Elo expanded history", "Elo 2020 history")]
    pairs += [(winner, component) for component in components]
    comparisons = [{"model": a, "reference": b, **paired_week_bootstrap(matches, forecasts[a], forecasts[b])} for a, b in pairs]
    provenance = json.loads((OUT_DIR / "provenance.json").read_text(encoding="utf-8"))
    result = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "selection": selection,
              "data_coverage": provenance["coverage"], "source_provenance": provenance, "results": rows, "comparisons": comparisons,
              "production_reference_sha256": {name: sha256(ensemble.models_dir / name) for name in [
                  "best_ensemble_meta.json", "catboost_production.joblib", "xgboost_production.joblib", "lightgbm_production.joblib",
                  "scaler_production_61feat.joblib", "ordinal_net_production.pt", "calibrator_phase5d.pt"]},
              "environment": {p: importlib.metadata.version(p) for p in ["numpy", "pandas", "scipy", "scikit-learn", "soccerdata"]},
              "production_changed": False}
    pd.concat(predictions).to_csv(OUT_DIR / "retrospective_predictions.csv", index=False)
    (BASE_DIR / "experiments/phase_b_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (BASE_DIR / "docs/phase_b_results.md").write_text(to_markdown(result), encoding="utf-8")
    print(to_markdown(result), flush=True)
    return result


def to_markdown(result):
    selection = result["selection"]
    coverage = result["data_coverage"]
    lines = ["# Phase B: historical backfill and model comparison", "",
             f"Generated: {result['generated_at_utc']}. Run `python -m experiments.run_phase_b`.", "",
             "## Data and evaluation contract", "",
             f"- {sum(r['matches'] for r in coverage):,} real EPL matches, 2005/06-2025/26; results/odds from Football-Data.",
             f"- {sum(r['xg_matches'] for r in coverage):,} accepted Understat xG pairs, 2014/15 onward. "
             f"{sum(r['xg_date_rejections'] for r in coverage)} date-disputed pairs excluded; pre-2014 xG stays missing.",
             "- Exact aliases, complete round-robin seasons, score consistency, duplicate and odds checks; no fabricated records or source values.",
             "- Raw sources, SHA256 hashes, coverage and rejected IDs: `data/phase_b/provenance.json`, `raw/`, `rejected_xg.csv` (gitignored). Existing cached-file retrieval times are unknown.",
             "- Hyperparameters selected on expanding 2022/23, 2023/24, 2024/25 folds, then frozen in `data/phase_b/selection.json` before retrospective scoring.",
             "- 2025/26 has already informed earlier project audits. These are retrospective comparisons, not fresh confirmatory evidence; no further tuning on this season.",
             "- Team strengths refit weekly on dates strictly before that week, within a 3-year window. Earlier 2025/26 results may update later 2025/26 forecasts; classifiers/scalers are fit before the season and stay fixed.",
             "- xG strengths minimize a fractional-count Poisson quasi-likelihood; they are opponent-adjusted statistical estimates, not observed player/tactical data.",
             "- Zero-centered strength priors and Elo initialization/shrinkage are model assumptions, not sourced measurements. No injury data or new player history is supplied.",
             "- Ten ordinal/residual features: Elo difference, goal and xG log scoring rates (home/away), xG attack/defence ratings (home/away), estimated home advantage. Rates use fixed xi=0.004; Elo uses its validation-selected settings.",
             "- Market residual uses Bet365 pre-closing probabilities as fixed logit offsets plus ridge corrections. Pre-closing snapshots have no guaranteed T-24h timestamp; closing odds are evaluation-only references.",
             "- More-history ablation compares the expanded-history Elo family with a separately tuned 2020-start family; both rating warm-up and classifier training history differ. It does not isolate a single causal effect.",
             "- Paired 95% intervals use 2,000 calendar-week block bootstrap resamples (seed 0); intervals are unadjusted for multiple comparisons.",
             "- Production models and the canonical `docs/benchmark_2025_2026.md` are unchanged.", "",
             "- Existing tree/neural component rows use their current raw probabilities, without new individual calibration or retraining. They are retrospective references, not extra candidates selected on this season.", "",
             "Sources: [Football-Data](https://football-data.co.uk/englandm.php), "
             "[Understat](https://understat.com/league/EPL/2014), "
             "[schedule adapter](https://soccerdata.readthedocs.io/en/latest/reference/understat.html), "
             "[Dixon and Coles (1997)](https://doi.org/10.1111/1467-9876.00065).", "",
             "## Validation-selected configurations", "", "| Family | Configuration | Validation log loss |", "|---|---|---:|"]
    for family, row in selection["selected"].items():
        lines.append(f"| {family} | {json.dumps(row['config'])} | {row['log_loss']:.6f} |")
    lines += ["", f"Standalone family selected before retrospective scoring: **{selection['validation_winner_standalone']}**.", "",
              "## 2025/26 retrospective check", "", "Lower log loss/RPS/Brier is better.", "",
              "| Model | n | Log loss | RPS | Brier | Accuracy | Argmax draws |", "|---|---:|---:|---:|---:|---:|---:|"]
    for family, row in result["results"].items():
        lines.append(f"| {family} | {row['n']} | {row['log_loss']:.4f} | {row['rps']:.4f} | {row['brier']:.4f} | {row['accuracy_argmax_pct']:.2f}% | {row['draws_predicted']} |")
    lines += ["", "## Paired comparisons", "", "Negative differences favor the first model.", "",
              "| Model minus reference | n | Log-loss difference [95% CI] | RPS difference [95% CI] |", "|---|---:|---|---|"]
    for pair in result["comparisons"]:
        ll, rps = pair["log_loss"], pair["rps"]
        lines.append(f"| {pair['model']} minus {pair['reference']} | {pair['n']} | {ll['difference']:+.4f} [{ll['ci95'][0]:+.4f}, {ll['ci95'][1]:+.4f}] | {rps['difference']:+.4f} [{rps['ci95'][0]:+.4f}, {rps['ci95'][1]:+.4f}] |")
    lines += ["", "## Coverage by season", "", "| Season | Results | Accepted xG | Date-disputed xG excluded | Bet365 pre-closing |", "|---|---:|---:|---:|---:|"]
    for row in coverage:
        lines.append(f"| {row['season']} | {row['matches']} | {row['xg_matches']} | {row['xg_date_rejections']} | {row['bet365_preclosing_matches']} |")
    lines += ["", "## Reproduce", "", "```powershell", "python -m src.data_collection.historical_backfill",
              "python -m experiments.run_phase_b --stage validation", "python -m experiments.run_phase_b --stage evaluate",
              "python -m pytest tests/test_phase_b.py -q", "```", "",
              "Use `historical_backfill --offline` to revalidate cached sources. All per-match forecasts are in "
              "`data/phase_b/retrospective_predictions.csv`; full-precision metrics, selection ledger and library versions "
              "are in `experiments/phase_b_results.json`. Selection checks source/code hashes before scoring.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["validation", "evaluate", "all"], default="all")
    args = parser.parse_args()
    history = pd.read_csv(OUT_DIR / "history.csv", parse_dates=["date"])
    if args.stage in ["validation", "all"]:
        frozen = validate(history[history.season < HOLDOUT].copy())
    else:
        frozen = json.loads((OUT_DIR / "selection.json").read_text(encoding="utf-8"))
    if args.stage in ["evaluate", "all"]:
        evaluate(history, frozen)
