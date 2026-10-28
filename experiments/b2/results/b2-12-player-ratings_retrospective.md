# b2-12-player-ratings: Do fitted player ratings for the confirmed or expected XI add to the odds-Elo score model? (retrospective)

Generated 2026-10-28T06:29:38.012703+00:00 by `python -m experiments.b2_harness b2-12-player-ratings --stage retrospective`. Registered 2026-10-28 in commit `05d8082aa4`.

**Hypothesis.** Arntzen & Hvattum (2021, grade A) found that combining team ratings with player ratings for the starting line-ups improved match forecasts. A ridge plus-minus rating of starters on Understat xG may carry line-up information that the odds Elo, built from earlier odds, cannot.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus odds_elo_poisson_from_2021. The expected-XI rating would be added to the production score model, and the confirmed-XI rating offered as a one-hour-before forecast (both separate steps with their own production tests), only if the respective paired 95% CI lies entirely below zero; otherwise not. Secondary (descriptive): odds_elo_poisson_from_2021 minus odds_elo_poisson_diag (cost of the short window) and each candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_players_confirmed | 380 | 1.0240 | 0.2080 |
| odds_elo_poisson_players_expected | 380 | 1.0249 | 0.2083 |
| odds_elo_poisson_from_2021 | 380 | 1.0242 | 0.2082 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_players_confirmed | odds_elo_poisson_from_2021 | 380 | -0.0003 [-0.0011, +0.0006] | -0.0002 [-0.0004, +0.0001] |
| odds_elo_poisson_players_confirmed | odds_elo_poisson_diag | 380 | +0.0022 [-0.0036, +0.0078] | +0.0003 [-0.0011, +0.0018] |
| odds_elo_poisson_players_confirmed | b365_preclosing_proportional | 380 | +0.0054 [-0.0054, +0.0160] | +0.0023 [-0.0008, +0.0054] |
| odds_elo_poisson_players_expected | odds_elo_poisson_from_2021 | 380 | +0.0007 [+0.0003, +0.0011] | +0.0001 [+0.0000, +0.0003] |
| odds_elo_poisson_players_expected | odds_elo_poisson_diag | 380 | +0.0032 [-0.0025, +0.0087] | +0.0006 [-0.0008, +0.0021] |
| odds_elo_poisson_players_expected | b365_preclosing_proportional | 380 | +0.0064 [-0.0051, +0.0173] | +0.0026 [-0.0006, +0.0058] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
