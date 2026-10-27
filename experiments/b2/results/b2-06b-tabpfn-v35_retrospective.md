# b2-06b-tabpfn-v35: Does TabPFN v3.5 beat the production GBDT ensemble on the same 61 features? (retrospective)

Generated 2026-10-27T19:10:38.723405+00:00 by `python -m experiments.b2_harness b2-06b-tabpfn-v35 --stage retrospective`. Registered 2026-10-28 in commit `afa0c0b7bb`.

**Hypothesis.** TabPFN-3.5 targets non-i.i.d. data with temporal splits (grade B, arXiv 2609.17895) and might do better than TabPFN v2, which was -0.0104 [-0.0206, +0.0002] against the GBDT ensemble in b2-06.

**Decision rule.** Primary: pooled development log-loss difference tabpfn_v3_5 minus gbdt_ensemble, with the b2-06 rule (CI entirely below zero and warm refit-plus-forecast under 10 minutes within 8 GB GPU memory). Because b2-09 made the odds-Elo score matrix (odds_elo_poisson_diag) the production match model, a winning v3.5 changes production only if it also beats odds_elo_poisson_diag with a CI entirely below zero; otherwise the result is recorded and production stays with the score matrix. Secondary (descriptive): tabpfn_v3_5 minus tabpfn_v2, minus odds_elo_lr and minus b365_preclosing_proportional, RPS. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabpfn_v3_5 | 380 | 1.0399 | 0.2130 |
| gbdt_ensemble | 380 | 1.0417 | 0.2125 |
| tabpfn_v2 | 380 | 1.0437 | 0.2138 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabpfn_v3_5 | gbdt_ensemble | 380 | -0.0018 [-0.0159, +0.0129] | +0.0005 [-0.0043, +0.0056] |
| tabpfn_v3_5 | tabpfn_v2 | 380 | -0.0038 [-0.0111, +0.0036] | -0.0007 [-0.0027, +0.0013] |
| tabpfn_v3_5 | odds_elo_poisson_diag | 380 | +0.0182 [-0.0036, +0.0377] | +0.0053 [-0.0016, +0.0116] |
| tabpfn_v3_5 | odds_elo_lr | 380 | +0.0159 [-0.0078, +0.0366] | +0.0045 [-0.0028, +0.0109] |
| tabpfn_v3_5 | b365_preclosing_proportional | 380 | +0.0213 [+0.0026, +0.0365] | +0.0073 [+0.0011, +0.0125] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
