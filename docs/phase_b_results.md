# Phase B: historical backfill and model comparison

Generated: 2026-10-18T08:44:25.251377+00:00. Run `python -m experiments.run_phase_b`.

## Data and evaluation contract

- 7,980 real EPL matches, 2005/06-2025/26; results/odds from Football-Data.
- 4,534 accepted Understat xG pairs, 2014/15 onward. 26 date-disputed pairs excluded; pre-2014 xG stays missing.
- Exact aliases, complete round-robin seasons, score consistency, duplicate and odds checks; no fabricated records or source values.
- Raw sources, SHA256 hashes, coverage and rejected IDs: `data/phase_b/provenance.json`, `raw/`, `rejected_xg.csv` (gitignored). Existing cached-file retrieval times are unknown.
- Hyperparameters selected on expanding 2022/23, 2023/24, 2024/25 folds, then frozen in `data/phase_b/selection.json` before retrospective scoring.
- 2025/26 has already informed earlier project audits. These are retrospective comparisons, not fresh confirmatory evidence; no further tuning on this season.
- Team strengths refit weekly on dates strictly before that week, within a 3-year window. Earlier 2025/26 results may update later 2025/26 forecasts; classifiers/scalers are fit before the season and stay fixed.
- xG strengths minimize a fractional-count Poisson quasi-likelihood; they are opponent-adjusted statistical estimates, not observed player/tactical data.
- Zero-centered strength priors and Elo initialization/shrinkage are model assumptions, not sourced measurements. No injury data or new player history is supplied.
- Ten ordinal/residual features: Elo difference, goal and xG log scoring rates (home/away), xG attack/defence ratings (home/away), estimated home advantage. Rates use fixed xi=0.004; Elo uses its validation-selected settings.
- Market residual uses Bet365 pre-closing probabilities as fixed logit offsets plus ridge corrections. Pre-closing snapshots have no guaranteed T-24h timestamp; closing odds are evaluation-only references.
- More-history ablation compares the expanded-history Elo family with a separately tuned 2020-start family; both rating warm-up and classifier training history differ. It does not isolate a single causal effect.
- Paired 95% intervals use 2,000 calendar-week block bootstrap resamples (seed 0); intervals are unadjusted for multiple comparisons.
- Production models and the canonical `docs/benchmark_2025_2026.md` are unchanged.

- Existing tree/neural component rows use their current raw probabilities, without new individual calibration or retraining. They are retrospective references, not extra candidates selected on this season.

Sources: [Football-Data](https://football-data.co.uk/englandm.php), [Understat](https://understat.com/league/EPL/2014), [schedule adapter](https://soccerdata.readthedocs.io/en/latest/reference/understat.html), [Dixon and Coles (1997)](https://doi.org/10.1111/1467-9876.00065).

## Validation-selected configurations

| Family | Configuration | Validation log loss |
|---|---|---:|
| Elo expanded history | {"k": 20, "home_advantage": 90} | 0.963955 |
| Elo 2020 history | {"k": 20, "home_advantage": 90} | 0.967959 |
| Poisson | {"xi": 0.004} | 0.970266 |
| Dixon-Coles | {"xi": 0.004} | 0.970234 |
| Opponent-adjusted xG Poisson | {"xi": 0.008} | 0.959493 |
| Ordinal logit (10 features) | {"penalty": 1.0} | 0.960315 |
| Market residual (pre-closing) | {"penalty": 1000.0} | 0.948340 |
| Bet365 pre-closing | {} | 0.948709 |

Standalone family selected before retrospective scoring: **Opponent-adjusted xG Poisson**.

## 2025/26 retrospective check

Lower log loss/RPS/Brier is better.

| Model | n | Log loss | RPS | Brier | Accuracy | Argmax draws |
|---|---:|---:|---:|---:|---:|---:|
| Elo expanded history | 380 | 1.0278 | 0.2096 | 0.6185 | 47.37% | 0 |
| Elo 2020 history | 380 | 1.0304 | 0.2101 | 0.6204 | 47.63% | 0 |
| Poisson | 380 | 1.0370 | 0.2101 | 0.6200 | 46.58% | 0 |
| Dixon-Coles | 380 | 1.0363 | 0.2101 | 0.6195 | 46.32% | 0 |
| Opponent-adjusted xG Poisson | 380 | 1.0349 | 0.2100 | 0.6216 | 48.68% | 0 |
| Ordinal logit (10 features) | 380 | 1.0280 | 0.2093 | 0.6185 | 47.89% | 0 |
| Market residual (pre-closing) | 380 | 1.0202 | 0.2061 | 0.6128 | 49.74% | 0 |
| Bet365 pre-closing | 380 | 1.0185 | 0.2057 | 0.6115 | 48.95% | 0 |
| Bet365 closing | 380 | 1.0131 | 0.2046 | 0.6082 | 49.74% | 0 |
| Market average closing | 380 | 1.0118 | 0.2045 | 0.6077 | 49.47% | 0 |
| Existing production ensemble | 380 | 1.0402 | 0.2119 | 0.6256 | 49.21% | 0 |
| Existing CatBoost (uncalibrated) | 380 | 1.0367 | 0.2111 | 0.6235 | 49.21% | 0 |
| Existing XGBoost (uncalibrated) | 380 | 1.0444 | 0.2131 | 0.6278 | 48.68% | 0 |
| Existing LightGBM (uncalibrated) | 380 | 1.0466 | 0.2142 | 0.6296 | 49.21% | 2 |
| Existing MatchOrdinalNet (uncalibrated) | 380 | 1.1926 | 0.2391 | 0.7118 | 46.32% | 46 |

## Paired comparisons

Negative differences favor the first model.

| Model minus reference | n | Log-loss difference [95% CI] | RPS difference [95% CI] |
|---|---:|---|---|
| Opponent-adjusted xG Poisson minus Existing production ensemble | 380 | -0.0053 [-0.0201, +0.0108] | -0.0018 [-0.0068, +0.0035] |
| Opponent-adjusted xG Poisson minus Bet365 pre-closing | 380 | +0.0164 [-0.0031, +0.0359] | +0.0043 [-0.0017, +0.0104] |
| Opponent-adjusted xG Poisson minus Market average closing | 380 | +0.0232 [+0.0048, +0.0416] | +0.0055 [-0.0004, +0.0117] |
| Market residual (pre-closing) minus Bet365 pre-closing | 380 | +0.0017 [-0.0008, +0.0043] | +0.0004 [-0.0003, +0.0010] |
| Elo expanded history minus Elo 2020 history | 380 | -0.0026 [-0.0080, +0.0029] | -0.0005 [-0.0018, +0.0009] |
| Opponent-adjusted xG Poisson minus Existing CatBoost (uncalibrated) | 380 | -0.0017 [-0.0172, +0.0144] | -0.0011 [-0.0062, +0.0042] |
| Opponent-adjusted xG Poisson minus Existing XGBoost (uncalibrated) | 380 | -0.0095 [-0.0236, +0.0057] | -0.0031 [-0.0079, +0.0019] |
| Opponent-adjusted xG Poisson minus Existing LightGBM (uncalibrated) | 380 | -0.0117 [-0.0288, +0.0053] | -0.0041 [-0.0093, +0.0011] |
| Opponent-adjusted xG Poisson minus Existing MatchOrdinalNet (uncalibrated) | 380 | -0.1576 [-0.2162, -0.1011] | -0.0290 [-0.0428, -0.0154] |

## Coverage by season

| Season | Results | Accepted xG | Date-disputed xG excluded | Bet365 pre-closing |
|---|---:|---:|---:|---:|
| 2005-2006 | 380 | 0 | 0 | 380 |
| 2006-2007 | 380 | 0 | 0 | 380 |
| 2007-2008 | 380 | 0 | 0 | 380 |
| 2008-2009 | 380 | 0 | 0 | 380 |
| 2009-2010 | 380 | 0 | 0 | 380 |
| 2010-2011 | 380 | 0 | 0 | 380 |
| 2011-2012 | 380 | 0 | 0 | 380 |
| 2012-2013 | 380 | 0 | 0 | 380 |
| 2013-2014 | 380 | 0 | 0 | 380 |
| 2014-2015 | 380 | 380 | 0 | 380 |
| 2015-2016 | 380 | 367 | 13 | 380 |
| 2016-2017 | 380 | 367 | 13 | 380 |
| 2017-2018 | 380 | 380 | 0 | 380 |
| 2018-2019 | 380 | 380 | 0 | 380 |
| 2019-2020 | 380 | 380 | 0 | 380 |
| 2020-2021 | 380 | 380 | 0 | 380 |
| 2021-2022 | 380 | 380 | 0 | 380 |
| 2022-2023 | 380 | 380 | 0 | 380 |
| 2023-2024 | 380 | 380 | 0 | 380 |
| 2024-2025 | 380 | 380 | 0 | 380 |
| 2025-2026 | 380 | 380 | 0 | 380 |

## Reproduce

```powershell
python -m src.data_collection.historical_backfill
python -m experiments.run_phase_b --stage validation
python -m experiments.run_phase_b --stage evaluate
python -m pytest tests/test_phase_b.py -q
```

Use `historical_backfill --offline` to revalidate cached sources. All per-match forecasts are in `data/phase_b/retrospective_predictions.csv`; full-precision metrics, selection ledger and library versions are in `experiments/phase_b_results.json`. Selection checks source/code hashes before scoring.
