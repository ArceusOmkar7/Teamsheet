# b2-09-production-model: Which production match model: the odds-Elo score matrix or the odds-Elo GBDT ensemble? (development)

Generated 2026-10-27T19:01:13.847535+00:00 by `python -m experiments.b2_harness b2-09-production-model --stage development`. Registered 2026-10-28 in commit `68867bb325`.

**Hypothesis.** b2-07 found the odds-Elo logit 0.023 better than the production GBDT recipe with odds Elo (2021/22-2024/25), and b2-08 found the odds-Elo Poisson score matrix 0.0035 better than that logit (2010/11-2024/25). On the production folds the score matrix should therefore beat the odds-Elo ensemble.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_diag minus gbdt_odds_elo_swap. If its paired 95% CI lies entirely above zero, the odds-Elo GBDT ensemble becomes the production match model. Otherwise (CI below zero or including zero) the score matrix becomes the production match model: it is at least as good, needs only results and pre-closing odds, and gives goal rates for the goal-difference output directly. Either way production changes in a separate step that keeps the pinned live-evaluation protocol frozen and re-runs the canonical benchmark. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| gbdt_odds_elo_swap | 1520 | 0.9783 | 0.2017 |
| gbdt_ensemble | 1520 | 0.9850 | 0.2038 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_diag | gbdt_odds_elo_swap | 1520 | -0.0234 [-0.0358, -0.0119] | -0.0062 [-0.0101, -0.0025] |
| odds_elo_poisson_diag | gbdt_ensemble | 1520 | -0.0300 [-0.0445, -0.0164] | -0.0083 [-0.0128, -0.0039] |
| odds_elo_poisson_diag | b365_preclosing_proportional | 1520 | +0.0091 [+0.0034, +0.0150] | +0.0032 [+0.0013, +0.0050] |
| gbdt_odds_elo_swap | gbdt_ensemble | 1520 | -0.0066 [-0.0122, -0.0008] | -0.0021 [-0.0039, -0.0001] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_diag: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
