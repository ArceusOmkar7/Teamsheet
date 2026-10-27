# b2-05-xg-elo: Does xG add to the odds-derived Elo? (retrospective)

Generated 2026-10-27T17:54:53.705248+00:00 by `python -m experiments.b2_harness b2-05-xg-elo --stage retrospective`. Registered 2026-10-27 in commit `f2fdaab959`.

**Hypothesis.** xG predicts future performance better than results (Brechot & Flepp 2020, grade B; Rubin 2023, grade B), and Phase B's xG Poisson was the strongest non-market forecaster. An Elo moved toward each match's xG-implied expected score should therefore add information to the odds-derived Elo (b2-03 default). Inside the market-anchored stack no gain is expected.

**Decision rule.** Primary: pooled development log-loss difference odds_xg_elo_lr minus odds_elo_lr_from_2015. If its paired 95% CI lies entirely below zero, the xG Elo joins the default covariate set for later B2 experiments from 2017/18 on and becomes a candidate production feature (separate decision). If the CI includes zero, it is not added. Secondary: xg_elo_lr minus odds_elo_lr_from_2015 (xG alone versus odds Elo), and anchored_b365_odds_xg_elo_lr minus b365_preclosing_proportional (added value over odds). The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_xg_elo_lr | 380 | 1.0223 | 0.2078 |
| xg_elo_lr | 380 | 1.0244 | 0.2084 |
| anchored_b365_odds_xg_elo_lr | 380 | 1.0193 | 0.2060 |
| odds_elo_lr_from_2015 | 380 | 1.0246 | 0.2084 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_xg_elo_lr | odds_elo_lr_from_2015 | 380 | -0.0023 [-0.0084, +0.0040] | -0.0006 [-0.0026, +0.0015] |
| odds_xg_elo_lr | b365_preclosing_proportional | 380 | +0.0037 [-0.0041, +0.0122] | +0.0020 [-0.0007, +0.0049] |
| xg_elo_lr | odds_elo_lr_from_2015 | 380 | -0.0002 [-0.0148, +0.0149] | +0.0000 [-0.0048, +0.0050] |
| xg_elo_lr | b365_preclosing_proportional | 380 | +0.0059 [-0.0062, +0.0186] | +0.0027 [-0.0018, +0.0074] |
| anchored_b365_odds_xg_elo_lr | odds_elo_lr_from_2015 | 380 | -0.0053 [-0.0160, +0.0058] | -0.0024 [-0.0055, +0.0008] |
| anchored_b365_odds_xg_elo_lr | b365_preclosing_proportional | 380 | +0.0008 [-0.0007, +0.0023] | +0.0002 [-0.0002, +0.0007] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
