# b2-06b-tabpfn-v35: Does TabPFN v3.5 beat the production GBDT ensemble on the same 61 features? (development)

Generated 2026-10-27T19:08:32.314233+00:00 by `python -m experiments.b2_harness b2-06b-tabpfn-v35 --stage development`. Registered 2026-10-28 in commit `afa0c0b7bb`.

**Hypothesis.** TabPFN-3.5 targets non-i.i.d. data with temporal splits (grade B, arXiv 2609.17895) and might do better than TabPFN v2, which was -0.0104 [-0.0206, +0.0002] against the GBDT ensemble in b2-06.

**Decision rule.** Primary: pooled development log-loss difference tabpfn_v3_5 minus gbdt_ensemble, with the b2-06 rule (CI entirely below zero and warm refit-plus-forecast under 10 minutes within 8 GB GPU memory). Because b2-09 made the odds-Elo score matrix (odds_elo_poisson_diag) the production match model, a winning v3.5 changes production only if it also beats odds_elo_poisson_diag with a CI entirely below zero; otherwise the result is recorded and production stays with the score matrix. Secondary (descriptive): tabpfn_v3_5 minus tabpfn_v2, minus odds_elo_lr and minus b365_preclosing_proportional, RPS. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabpfn_v3_5 | 1520 | 0.9749 | 0.2012 |
| gbdt_ensemble | 1520 | 0.9850 | 0.2038 |
| tabpfn_v2 | 1520 | 0.9745 | 0.2004 |
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| odds_elo_lr | 1520 | 0.9557 | 0.1956 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabpfn_v3_5 | gbdt_ensemble | 1520 | -0.0101 [-0.0167, -0.0034] | -0.0025 [-0.0044, -0.0007] |
| tabpfn_v3_5 | tabpfn_v2 | 1520 | +0.0003 [-0.0056, +0.0065] | +0.0008 [-0.0008, +0.0026] |
| tabpfn_v3_5 | odds_elo_poisson_diag | 1520 | +0.0199 [+0.0071, +0.0339] | +0.0057 [+0.0017, +0.0102] |
| tabpfn_v3_5 | odds_elo_lr | 1520 | +0.0192 [+0.0058, +0.0337] | +0.0056 [+0.0014, +0.0103] |
| tabpfn_v3_5 | b365_preclosing_proportional | 1520 | +0.0290 [+0.0177, +0.0415] | +0.0089 [+0.0055, +0.0130] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- tabpfn_v3_5: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
