# b2-05-xg-elo: Does xG add to the odds-derived Elo? (development)

Generated 2026-10-27T17:53:13.460153+00:00 by `python -m experiments.b2_harness b2-05-xg-elo --stage development`. Registered 2026-10-27 in commit `f2fdaab959`.

**Hypothesis.** xG predicts future performance better than results (Brechot & Flepp 2020, grade B; Rubin 2023, grade B), and Phase B's xG Poisson was the strongest non-market forecaster. An Elo moved toward each match's xG-implied expected score should therefore add information to the odds-derived Elo (b2-03 default). Inside the market-anchored stack no gain is expected.

**Decision rule.** Primary: pooled development log-loss difference odds_xg_elo_lr minus odds_elo_lr_from_2015. If its paired 95% CI lies entirely below zero, the xG Elo joins the default covariate set for later B2 experiments from 2017/18 on and becomes a candidate production feature (separate decision). If the CI includes zero, it is not added. Secondary: xg_elo_lr minus odds_elo_lr_from_2015 (xG alone versus odds Elo), and anchored_b365_odds_xg_elo_lr minus b365_preclosing_proportional (added value over odds). The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_xg_elo_lr | 3040 | 0.9598 | 0.1969 |
| xg_elo_lr | 3040 | 0.9616 | 0.1976 |
| anchored_b365_odds_xg_elo_lr | 3040 | 0.9519 | 0.1946 |
| odds_elo_lr_from_2015 | 3040 | 0.9604 | 0.1973 |
| b365_preclosing_proportional | 3040 | 0.9502 | 0.1942 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_xg_elo_lr | odds_elo_lr_from_2015 | 3040 | -0.0006 [-0.0026, +0.0014] | -0.0003 [-0.0009, +0.0003] |
| odds_xg_elo_lr | b365_preclosing_proportional | 3040 | +0.0096 [+0.0054, +0.0141] | +0.0027 [+0.0015, +0.0040] |
| xg_elo_lr | odds_elo_lr_from_2015 | 3040 | +0.0011 [-0.0035, +0.0060] | +0.0004 [-0.0011, +0.0019] |
| xg_elo_lr | b365_preclosing_proportional | 3040 | +0.0113 [+0.0056, +0.0172] | +0.0034 [+0.0018, +0.0052] |
| anchored_b365_odds_xg_elo_lr | odds_elo_lr_from_2015 | 3040 | -0.0085 [-0.0131, -0.0042] | -0.0027 [-0.0040, -0.0015] |
| anchored_b365_odds_xg_elo_lr | b365_preclosing_proportional | 3040 | +0.0017 [-0.0000, +0.0036] | +0.0004 [-0.0000, +0.0008] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_xg_elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- xg_elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- anchored_b365_odds_xg_elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
