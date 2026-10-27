# b2-03-ratings: Rating upgrades: pi-ratings and odds-derived Elo versus the result Elo (development)

Generated 2026-10-27T17:30:21.629222+00:00 by `python -m experiments.b2_harness b2-03-ratings --stage development`. Registered 2026-10-27 in commit `80a734da4e`.

**Hypothesis.** Pi-ratings (Constantinou & Fenton 2013, grade B: 'outperform considerably' Elo variants) and Elo updated from past pre-match odds (Wunderlich & Memmert 2018, grade A: odds-Elo beats goal- and result-based Elo) forecast better than the Phase B goal-margin Elo as one-covariate logits. Inside the market-anchored stack none of them is expected to add information, since b2-02 found the Elo adds none.

**Decision rule.** Two primary comparisons (unadjusted 95% CIs, multiplicity acknowledged): pi_lr minus elo_lr and odds_elo_lr minus elo_lr, pooled development log loss. A rating whose CI lies entirely below zero replaces the Elo as the default rating covariate for later B2 experiments (preseason priors, learner swap); if both qualify, the one with lower pooled log loss is the default. If neither qualifies, the Elo stays the default. Secondary: each anchored_b365_* minus b365_preclosing_proportional; a CI entirely below zero would mean that rating adds information to pre-closing odds. Production is not changed by this experiment. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| pi_lr | 5700 | 0.9779 | 0.1998 |
| odds_elo_lr | 5700 | 0.9712 | 0.1977 |
| anchored_b365_pi_lr | 5700 | 0.9608 | 0.1949 |
| anchored_b365_odds_elo_lr | 5700 | 0.9609 | 0.1949 |
| anchored_b365_elo_lr | 5700 | 0.9609 | 0.1949 |
| elo_lr | 5700 | 0.9778 | 0.1999 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| pi_lr | elo_lr | 5700 | +0.0001 [-0.0034, +0.0037] | -0.0001 [-0.0012, +0.0009] |
| pi_lr | b365_preclosing_proportional | 5700 | +0.0176 [+0.0128, +0.0223] | +0.0050 [+0.0036, +0.0064] |
| odds_elo_lr | elo_lr | 5700 | -0.0066 [-0.0108, -0.0028] | -0.0022 [-0.0035, -0.0010] |
| odds_elo_lr | b365_preclosing_proportional | 5700 | +0.0109 [+0.0072, +0.0146] | +0.0029 [+0.0018, +0.0040] |
| anchored_b365_pi_lr | elo_lr | 5700 | -0.0170 [-0.0212, -0.0129] | -0.0050 [-0.0063, -0.0038] |
| anchored_b365_pi_lr | b365_preclosing_proportional | 5700 | +0.0005 [-0.0004, +0.0015] | +0.0001 [-0.0001, +0.0003] |
| anchored_b365_odds_elo_lr | elo_lr | 5700 | -0.0169 [-0.0211, -0.0127] | -0.0050 [-0.0063, -0.0038] |
| anchored_b365_odds_elo_lr | b365_preclosing_proportional | 5700 | +0.0006 [-0.0002, +0.0014] | +0.0001 [-0.0001, +0.0003] |
| anchored_b365_elo_lr | elo_lr | 5700 | -0.0169 [-0.0211, -0.0129] | -0.0050 [-0.0063, -0.0038] |
| anchored_b365_elo_lr | b365_preclosing_proportional | 5700 | +0.0006 [-0.0001, +0.0013] | +0.0002 [-0.0000, +0.0003] |
| pi_lr | odds_elo_lr | 5700 | +0.0067 [+0.0025, +0.0111] | +0.0021 [+0.0008, +0.0034] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- pi_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- anchored_b365_pi_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- anchored_b365_odds_elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- anchored_b365_elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
