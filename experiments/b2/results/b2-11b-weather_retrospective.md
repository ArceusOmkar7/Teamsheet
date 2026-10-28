# b2-11b-weather: Does kick-off weather add to the odds-Elo score model? (retrospective)

Generated 2026-10-28T06:26:47.432182+00:00 by `python -m experiments.b2_harness b2-11b-weather --stage retrospective`. Registered 2026-10-28 in commit `05d8082aa4`.

**Hypothesis.** docs/domain_knowledge.md item 9: weather is a low-expectation context check; rain and wind could lower scoring and change draw rates.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_weather minus odds_elo_poisson_from_2020. Weather is pursued (a separate pre-registered test with forecast rather than observed weather) only if the paired 95% CI lies entirely below zero; otherwise not. Secondary (descriptive): odds_elo_poisson_from_2020 minus odds_elo_poisson_diag (cost of the short training window) and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_weather | 380 | 1.0254 | 0.2085 |
| odds_elo_poisson_from_2020 | 380 | 1.0260 | 0.2086 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_weather | odds_elo_poisson_from_2020 | 380 | -0.0006 [-0.0035, +0.0023] | -0.0001 [-0.0010, +0.0009] |
| odds_elo_poisson_weather | odds_elo_poisson_diag | 380 | +0.0037 [-0.0041, +0.0113] | +0.0008 [-0.0012, +0.0028] |
| odds_elo_poisson_weather | b365_preclosing_proportional | 380 | +0.0069 [-0.0056, +0.0190] | +0.0028 [-0.0008, +0.0063] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
