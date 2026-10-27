# b2-04-squad-value: Transfermarkt squad market value as a rating covariate (development)

Generated 2026-10-27T17:39:47.743594+00:00 by `python -m experiments.b2_harness b2-04-squad-value --stage development`. Registered 2026-10-27 in commit `1b07fa92e4`.

**Hypothesis.** Squad market value carries information about team strength that results- and odds-based ratings learn slowly, especially after summer transfers and for promoted clubs (538: preseason Transfermarkt value improved RPS by 0.0011, grade B; Peeters 2018, grade B). Adding the log home/away squad-value ratio to the b2-03 default rating (odds-derived Elo) should lower log loss. Inside the market-anchored stack no gain is expected (b2-02/b2-03).

**Decision rule.** Primary: pooled development log-loss difference odds_elo_value_lr minus odds_elo_lr. If its paired 95% CI lies entirely below zero, squad value joins the default covariate set for later B2 experiments (learner swap) and becomes a candidate production feature, subject to a separate production decision that weighs the Transfermarkt terms. If the CI includes zero, squad value is not added. Secondary: value_lr minus odds_elo_lr (standalone strength of value alone), and anchored_b365_odds_elo_value_lr minus b365_preclosing_proportional (added value over odds). The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_value_lr | 5700 | 0.9714 | 0.1978 |
| value_lr | 5700 | 0.9865 | 0.2028 |
| anchored_b365_odds_elo_value_lr | 5700 | 0.9609 | 0.1949 |
| odds_elo_lr | 5700 | 0.9712 | 0.1977 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_value_lr | odds_elo_lr | 5700 | +0.0002 [-0.0006, +0.0010] | +0.0000 [-0.0001, +0.0002] |
| odds_elo_value_lr | b365_preclosing_proportional | 5700 | +0.0111 [+0.0074, +0.0148] | +0.0030 [+0.0019, +0.0041] |
| value_lr | odds_elo_lr | 5700 | +0.0153 [+0.0101, +0.0205] | +0.0050 [+0.0034, +0.0066] |
| value_lr | b365_preclosing_proportional | 5700 | +0.0262 [+0.0209, +0.0319] | +0.0080 [+0.0062, +0.0097] |
| anchored_b365_odds_elo_value_lr | odds_elo_lr | 5700 | -0.0103 [-0.0138, -0.0068] | -0.0028 [-0.0038, -0.0018] |
| anchored_b365_odds_elo_value_lr | b365_preclosing_proportional | 5700 | +0.0006 [-0.0002, +0.0013] | +0.0001 [-0.0001, +0.0003] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_value_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- value_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- anchored_b365_odds_elo_value_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
