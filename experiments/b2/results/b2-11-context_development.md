# b2-11-context: Do league rest or a referee home-bias term add to the odds-Elo score model? (development)

Generated 2026-10-28T06:24:25.116303+00:00 by `python -m experiments.b2_harness b2-11-context --stage development`. Registered 2026-10-28 in commit `05d8082aa4`.

**Hypothesis.** docs/domain_knowledge.md item 9 lists rest, congestion, referee and weather as low-expectation context checks: published effects are small and the market may already price them. Keep only what survives the paired test.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus odds_elo_poisson_diag. A covariate is added to the production score model (separate step with its own refit, live inputs and benchmark) only if its paired 95% CI lies entirely below zero; otherwise not. Secondary (descriptive): each candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_rest | 5700 | 0.9680 | 0.1973 |
| odds_elo_poisson_referee | 5700 | 0.9680 | 0.1973 |
| odds_elo_poisson_diag | 5700 | 0.9677 | 0.1972 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_rest | odds_elo_poisson_diag | 5700 | +0.0003 [+0.0000, +0.0006] | +0.0001 [+0.0000, +0.0002] |
| odds_elo_poisson_rest | b365_preclosing_proportional | 5700 | +0.0077 [+0.0047, +0.0108] | +0.0025 [+0.0016, +0.0034] |
| odds_elo_poisson_referee | odds_elo_poisson_diag | 5700 | +0.0004 [-0.0003, +0.0010] | +0.0001 [-0.0001, +0.0003] |
| odds_elo_poisson_referee | b365_preclosing_proportional | 5700 | +0.0077 [+0.0047, +0.0109] | +0.0025 [+0.0016, +0.0035] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_rest: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_referee: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
