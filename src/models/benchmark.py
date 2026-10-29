"""
src/models/benchmark.py
========================
Holdout benchmark for 1X2 probabilities against market and public-method baselines (A5, #0007).

Inputs:  data/processed/match_features.csv, matches.csv, data/raw/football_data/combined_football_data.csv,
         data/phase_b/history.csv and Football-Data E0 shots on target (production score model and the
         previous odds-Elo-only score model, refit here on seasons before the holdout),
         previous production ensemble in models/ (kept as a comparison row).
Outputs: experiments/benchmark_<season>.json and docs/benchmark_<season>.md

Design decisions:
  - Markets are labelled by what Football-Data actually provides: columns without "C" are pre-closing odds
    collected Friday/Tuesday afternoon; "C" columns are closing odds. Overround removed proportionally.
  - Sources with partial coverage (e.g. Pinnacle closing) are scored only on the matches they cover and
    the model is compared on that same subset; n is always reported.
  - Headline metrics: log loss and RPS (ordered H > D > A). Accuracy is reported but is not a target.
  - Model vs benchmark differences use a paired bootstrap (resampling matches) with a 95% interval.
  - Every non-market baseline is fit only on seasons before the holdout.

Run: python -m src.models.benchmark            (holdout season 2025-2026)
"""

import json
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.models.poisson_baseline import walk_forward_probs
from src.preprocessing.entity_resolver import resolve_team_id
from src.utils.config import PROCESSED_DIR, RAW_FOOTBALL_DATA_DIR

LABELS = {"H": 0, "D": 1, "A": 2}
POISSON_XI = 0.004  # tuned on 2024/25 validation (grid 0-0.016); see projectmem note
N_BOOT = 2000
MARKET_SOURCES = {
    "Bet365 pre-closing (Fri/Tue)": ("B365H", "B365D", "B365A"),
    "Bet365 closing": ("B365CH", "B365CD", "B365CA"),
    "Market average pre-closing": ("AvgH", "AvgD", "AvgA"),
    "Market average closing": ("AvgCH", "AvgCD", "AvgCA"),
    "Pinnacle closing": ("PSCH", "PSCD", "PSCA"),
}


def log_loss_per_match(P, y):
    return -np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1.0))


def rps_per_match(P, y):
    Y = np.eye(3)[y]
    return 0.5 * ((np.cumsum(P, 1)[:, :2] - np.cumsum(Y, 1)[:, :2]) ** 2).sum(1)


def brier_per_match(P, y):
    return ((P - np.eye(3)[y]) ** 2).sum(1)


def summarize(P, y):
    return {
        "n": int(len(y)),
        "log_loss": round(float(log_loss_per_match(P, y).mean()), 4),
        "rps": round(float(rps_per_match(P, y).mean()), 4),
        "brier": round(float(brier_per_match(P, y).mean()), 4),
        "accuracy_argmax_pct": round(float((P.argmax(1) == y).mean() * 100), 2),
        "draws_predicted": int((P.argmax(1) == 1).sum()),
    }


def paired_bootstrap(model_loss, bench_loss, seed=0):
    """Mean(model - benchmark) and 95% interval; negative = model better."""
    d = model_loss - bench_loss
    rng = np.random.default_rng(seed)
    boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(N_BOOT)]
    return round(float(d.mean()), 4), [round(float(x), 4) for x in np.percentile(boots, [2.5, 97.5])]


def market_probs(matches: pd.DataFrame) -> dict:
    """{source: DataFrame indexed by match_id with p_home/p_draw/p_away} for every market source."""
    fd = pd.read_csv(RAW_FOOTBALL_DATA_DIR / "combined_football_data.csv", low_memory=False)
    fd["date"] = pd.to_datetime(fd["Date"], dayfirst=True, errors="coerce").dt.strftime("%Y-%m-%d")
    fd["home_team_id"] = [resolve_team_id(t) for t in fd["HomeTeam"]]
    fd["away_team_id"] = [resolve_team_id(t) for t in fd["AwayTeam"]]
    fd = fd.merge(matches[["match_id", "date", "home_team_id", "away_team_id"]],
                  on=["date", "home_team_id", "away_team_id"], how="inner")
    out = {}
    for name, cols in MARKET_SOURCES.items():
        if not all(c in fd.columns for c in cols):
            continue
        sub = fd.dropna(subset=list(cols))
        inv = 1.0 / sub[list(cols)].astype(float).values
        p = inv / inv.sum(1, keepdims=True)
        out[name] = pd.DataFrame(p, index=sub["match_id"], columns=["p_home", "p_draw", "p_away"])
    return out


PRODUCTION = "Production score model (odds-Elo + SoT-Elo Poisson, b2-16)"
PREVIOUS_SCORE_MODEL = "Previous production score model (odds-Elo Poisson, b2-09)"


def run(holdout: str = "2025-2026") -> dict:
    mf = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    matches = pd.read_csv(PROCESSED_DIR / "matches.csv")
    test = mf[mf["season"] == holdout].set_index("match_id")
    dev = mf[(mf["season"] < holdout)]
    y_all = test["result_label"].map(LABELS)

    candidates = {}
    # Production score model (b2-09 + b2-16) and the b2-09 odds-Elo-only one, fitted only on seasons before the holdout.
    from src.models.score_model import HISTORY_PATH, ScoreModel, covariate_frame
    history = pd.read_csv(HISTORY_PATH, parse_dates=["date"])
    history = history[history.season <= holdout]
    last = max(s for s in history.season.unique() if s < holdout)
    x = covariate_frame(history).reindex(test.index)
    score_models = {PRODUCTION: ScoreModel.fit(history[history.season < holdout], last),
                    PREVIOUS_SCORE_MODEL: ScoreModel.fit(history[history.season < holdout], last, ["odds_elo_diff"])}
    score_probs = {name: pd.DataFrame(model.predict_proba(x[model.params["covariates"]]), index=test.index,
                                      columns=["p_home", "p_draw", "p_away"]) for name, model in score_models.items()}
    candidates[PRODUCTION] = score_probs[PRODUCTION]

    from src.models.ensemble import ProductionEnsemble
    ens = ProductionEnsemble()
    baselines = {PREVIOUS_SCORE_MODEL: score_probs[PREVIOUS_SCORE_MODEL],
                 "Previous production ensemble (calibrated)": pd.DataFrame(
        ens.predict_proba(test[ens.feature_names]), index=test.index, columns=["p_home", "p_draw", "p_away"])}
    baselines |= dict(market_probs(matches))
    freq = dev["result_label"].map(LABELS).value_counts(normalize=True).sort_index().values
    baselines["Uniform (1/3 each)"] = pd.DataFrame(np.full((len(test), 3), 1 / 3), index=test.index, columns=["p_home", "p_draw", "p_away"])
    baselines["Class frequency (dev seasons)"] = pd.DataFrame(np.tile(freq, (len(test), 1)), index=test.index, columns=["p_home", "p_draw", "p_away"])
    lr = LogisticRegression(max_iter=2000).fit(dev[["elo_diff"]], dev["result_label"].map(LABELS))
    baselines["Logistic regression on Elo difference"] = pd.DataFrame(lr.predict_proba(test[["elo_diff"]]), index=test.index, columns=["p_home", "p_draw", "p_away"])
    baselines["Time-decayed Poisson team strength"] = walk_forward_probs(matches, test.index, POISSON_XI)

    rows, comparisons = {}, {}
    model_name = PRODUCTION
    for name, probs in {**candidates, **baselines}.items():
        ids = test.index.intersection(probs.index)
        rows[name] = summarize(probs.loc[ids].values, y_all.loc[ids].values)
    m = candidates[model_name]
    for name, probs in baselines.items():
        ids = test.index.intersection(probs.index)
        y = y_all.loc[ids].values
        Pm, Pb = m.loc[ids].values, probs.loc[ids].values
        comparisons[name] = {
            "n": int(len(ids)),
            "log_loss_diff": paired_bootstrap(log_loss_per_match(Pm, y), log_loss_per_match(Pb, y)),
            "rps_diff": paired_bootstrap(rps_per_match(Pm, y), rps_per_match(Pb, y)),
        }
    return {"holdout": holdout, "n_matches": int(len(test)), "results": rows,
            "model_vs_baseline": {"model": model_name, "comparisons": comparisons},
            "poisson_xi": POISSON_XI}


def to_markdown(res: dict) -> str:
    lines = [f"# Holdout benchmark: {res['holdout']} ({res['n_matches']} matches)", "",
             "Generated by `python -m src.models.benchmark`. Lower log loss / RPS / Brier is better.",
             "Market odds are de-vigged proportionally. 'Pre-closing' odds are collected Friday/Tuesday afternoon "
             "(football-data.co.uk notes); 'closing' odds are the last prices before kick-off.", "",
             "| Model / benchmark | n | Log loss | RPS | Brier | Accuracy (argmax) | Draws predicted |",
             "|---|---|---|---|---|---|---|"]
    for name, r in res["results"].items():
        lines.append(f"| {name} | {r['n']} | {r['log_loss']:.4f} | {r['rps']:.4f} | {r['brier']:.4f} | "
                     f"{r['accuracy_argmax_pct']:.2f}% | {r['draws_predicted']} |")
    mv = res["model_vs_baseline"]
    lines += ["", f"## {mv['model']} minus each baseline (paired bootstrap, 95% interval; negative = model better)", "",
              "| Baseline | n | Log loss diff [95% CI] | RPS diff [95% CI] |", "|---|---|---|---|"]
    for name, c in mv["comparisons"].items():
        (ld, lci), (rd, rci) = c["log_loss_diff"], c["rps_diff"]
        lines.append(f"| {name} | {c['n']} | {ld:+.4f} [{lci[0]:+.4f}, {lci[1]:+.4f}] | {rd:+.4f} [{rci[0]:+.4f}, {rci[1]:+.4f}] |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    season = sys.argv[1] if len(sys.argv) > 1 else "2025-2026"
    result = run(season)
    tag = season.replace("-", "_")
    with open(f"experiments/benchmark_{tag}.json", "w") as f:
        json.dump(result, f, indent=2)
    md = to_markdown(result)
    with open(f"docs/benchmark_{tag}.md", "w", encoding="utf-8") as f:
        f.write(md)
    print(md)
