# b2-10-importance-no-crowd: Do match importance or a no-crowd term add to the odds-Elo score model? (retrospective)

Generated 2026-10-28T06:13:30.572472+00:00 by `python -m experiments.b2_harness b2-10-importance-no-crowd --stage retrospective`. Registered 2026-10-28 in commit `76af6db013`.

**Hypothesis.** docs/domain_knowledge.md item 7: stakes (title, Europe, relegation) may change effort late in the season, and home advantage vanished behind closed doors in 2020/21. Either could add information to the production odds-Elo score model, although the odds behind the rating may already price stakes in.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus odds_elo_poisson_diag. A covariate is added to the production score model (a separate step with its own production refit and benchmark) only if its paired 95% CI lies entirely below zero; otherwise it is not added. Secondary (descriptive): the 2020/21 per-season log loss of odds_elo_poisson_no_crowd against the default (the only development season the term can change), and each candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_importance | 380 | 1.0209 | 0.2075 |
| odds_elo_poisson_no_crowd | 380 | 1.0219 | 0.2078 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_importance | odds_elo_poisson_diag | 380 | -0.0009 [-0.0029, +0.0012] | -0.0003 [-0.0009, +0.0004] |
| odds_elo_poisson_importance | b365_preclosing_proportional | 380 | +0.0023 [-0.0098, +0.0134] | +0.0017 [-0.0018, +0.0050] |
| odds_elo_poisson_no_crowd | odds_elo_poisson_diag | 380 | +0.0002 [-0.0007, +0.0009] | +0.0001 [-0.0002, +0.0003] |
| odds_elo_poisson_no_crowd | b365_preclosing_proportional | 380 | +0.0034 [-0.0083, +0.0146] | +0.0021 [-0.0015, +0.0053] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
