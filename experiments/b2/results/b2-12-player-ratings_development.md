# b2-12-player-ratings: Do fitted player ratings for the confirmed or expected XI add to the odds-Elo score model? (development)

Generated 2026-10-28T06:28:58.337158+00:00 by `python -m experiments.b2_harness b2-12-player-ratings --stage development`. Registered 2026-10-28 in commit `05d8082aa4`.

**Hypothesis.** Arntzen & Hvattum (2021, grade A) found that combining team ratings with player ratings for the starting line-ups improved match forecasts. A ridge plus-minus rating of starters on Understat xG may carry line-up information that the odds Elo, built from earlier odds, cannot.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus odds_elo_poisson_from_2021. The expected-XI rating would be added to the production score model, and the confirmed-XI rating offered as a one-hour-before forecast (both separate steps with their own production tests), only if the respective paired 95% CI lies entirely below zero; otherwise not. Secondary (descriptive): odds_elo_poisson_from_2021 minus odds_elo_poisson_diag (cost of the short window) and each candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_players_confirmed | 1140 | 0.9637 | 0.1983 |
| odds_elo_poisson_players_expected | 1140 | 0.9637 | 0.1983 |
| odds_elo_poisson_from_2021 | 1140 | 0.9624 | 0.1978 |
| odds_elo_poisson_diag | 1140 | 0.9591 | 0.1968 |
| b365_preclosing_proportional | 1140 | 0.9487 | 0.1934 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_players_confirmed | odds_elo_poisson_from_2021 | 1140 | +0.0012 [-0.0019, +0.0040] | +0.0005 [-0.0004, +0.0014] |
| odds_elo_poisson_players_confirmed | odds_elo_poisson_diag | 1140 | +0.0045 [-0.0004, +0.0092] | +0.0014 [-0.0001, +0.0029] |
| odds_elo_poisson_players_confirmed | b365_preclosing_proportional | 1140 | +0.0150 [+0.0072, +0.0229] | +0.0049 [+0.0025, +0.0075] |
| odds_elo_poisson_players_expected | odds_elo_poisson_from_2021 | 1140 | +0.0013 [-0.0033, +0.0055] | +0.0006 [-0.0009, +0.0019] |
| odds_elo_poisson_players_expected | odds_elo_poisson_diag | 1140 | +0.0046 [-0.0011, +0.0102] | +0.0015 [-0.0003, +0.0033] |
| odds_elo_poisson_players_expected | b365_preclosing_proportional | 1140 | +0.0150 [+0.0070, +0.0233] | +0.0050 [+0.0024, +0.0076] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_players_confirmed: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_players_expected: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
