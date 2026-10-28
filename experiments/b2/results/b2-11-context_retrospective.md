# b2-11-context: Do league rest or a referee home-bias term add to the odds-Elo score model? (retrospective)

Generated 2026-10-28T06:24:54.816030+00:00 by `python -m experiments.b2_harness b2-11-context --stage retrospective`. Registered 2026-10-28 in commit `05d8082aa4`.

**Hypothesis.** docs/domain_knowledge.md item 9 lists rest, congestion, referee and weather as low-expectation context checks: published effects are small and the market may already price them. Keep only what survives the paired test.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus odds_elo_poisson_diag. A covariate is added to the production score model (separate step with its own refit, live inputs and benchmark) only if its paired 95% CI lies entirely below zero; otherwise not. Secondary (descriptive): each candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_rest | 380 | 1.0215 | 0.2077 |
| odds_elo_poisson_referee | 380 | 1.0241 | 0.2086 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_rest | odds_elo_poisson_diag | 380 | -0.0002 [-0.0005, +0.0002] | -0.0001 [-0.0001, +0.0000] |
| odds_elo_poisson_rest | b365_preclosing_proportional | 380 | +0.0030 [-0.0084, +0.0141] | +0.0020 [-0.0015, +0.0052] |
| odds_elo_poisson_referee | odds_elo_poisson_diag | 380 | +0.0024 [+0.0004, +0.0044] | +0.0008 [+0.0002, +0.0015] |
| odds_elo_poisson_referee | b365_preclosing_proportional | 380 | +0.0056 [-0.0065, +0.0174] | +0.0029 [-0.0008, +0.0063] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
