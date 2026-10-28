# b2-11b-weather: Does kick-off weather add to the odds-Elo score model? (development)

Generated 2026-10-28T06:26:15.746751+00:00 by `python -m experiments.b2_harness b2-11b-weather --stage development`. Registered 2026-10-28 in commit `05d8082aa4`.

**Hypothesis.** docs/domain_knowledge.md item 9: weather is a low-expectation context check; rain and wind could lower scoring and change draw rates.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_weather minus odds_elo_poisson_from_2020. Weather is pursued (a separate pre-registered test with forecast rather than observed weather) only if the paired 95% CI lies entirely below zero; otherwise not. Secondary (descriptive): odds_elo_poisson_from_2020 minus odds_elo_poisson_diag (cost of the short training window) and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_weather | 1520 | 0.9656 | 0.1986 |
| odds_elo_poisson_from_2020 | 1520 | 0.9615 | 0.1973 |
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_weather | odds_elo_poisson_from_2020 | 1520 | +0.0041 [+0.0005, +0.0083] | +0.0012 [+0.0001, +0.0025] |
| odds_elo_poisson_weather | odds_elo_poisson_diag | 1520 | +0.0107 [+0.0017, +0.0197] | +0.0031 [+0.0005, +0.0060] |
| odds_elo_poisson_weather | b365_preclosing_proportional | 1520 | +0.0198 [+0.0107, +0.0294] | +0.0063 [+0.0036, +0.0092] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_weather: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
