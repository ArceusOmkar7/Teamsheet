# b2-10-importance-no-crowd: Do match importance or a no-crowd term add to the odds-Elo score model? (development)

Generated 2026-10-28T06:11:18.640802+00:00 by `python -m experiments.b2_harness b2-10-importance-no-crowd --stage development`. Registered 2026-10-28 in commit `76af6db013`.

**Hypothesis.** docs/domain_knowledge.md item 7: stakes (title, Europe, relegation) may change effort late in the season, and home advantage vanished behind closed doors in 2020/21. Either could add information to the production odds-Elo score model, although the odds behind the rating may already price stakes in.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus odds_elo_poisson_diag. A covariate is added to the production score model (a separate step with its own production refit and benchmark) only if its paired 95% CI lies entirely below zero; otherwise it is not added. Secondary (descriptive): the 2020/21 per-season log loss of odds_elo_poisson_no_crowd against the default (the only development season the term can change), and each candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_importance | 5700 | 0.9671 | 0.1971 |
| odds_elo_poisson_no_crowd | 5700 | 0.9678 | 0.1972 |
| odds_elo_poisson_diag | 5700 | 0.9677 | 0.1972 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_importance | odds_elo_poisson_diag | 5700 | -0.0005 [-0.0014, +0.0002] | -0.0001 [-0.0004, +0.0001] |
| odds_elo_poisson_importance | b365_preclosing_proportional | 5700 | +0.0068 [+0.0037, +0.0099] | +0.0023 [+0.0013, +0.0032] |
| odds_elo_poisson_no_crowd | odds_elo_poisson_diag | 5700 | +0.0002 [-0.0000, +0.0004] | +0.0000 [-0.0000, +0.0001] |
| odds_elo_poisson_no_crowd | b365_preclosing_proportional | 5700 | +0.0075 [+0.0044, +0.0107] | +0.0024 [+0.0015, +0.0034] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_importance: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_no_crowd: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
