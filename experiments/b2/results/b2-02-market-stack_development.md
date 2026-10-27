# b2-02-market-stack: Market-anchored stack: does Elo add information to pre-closing odds? (development)

Generated 2026-10-27T17:18:52.985362+00:00 by `python -m experiments.b2_harness b2-02-market-stack --stage development`. Registered 2026-10-27 in commit `b9ceea1d88`.

**Hypothesis.** Pre-match odds carry more information than result-based Elo (Wunderlich & Memmert 2018, grade A), so Elo should add little or nothing once de-vigged Bet365 pre-closing probabilities are in the forecast. Separately, a market-only recalibration (free market weight and outcome intercepts) tests whether the pre-closing market is miscalibrated in a way a two-parameter correction can fix; b2-01a/b found de-vig and AH corrections change nothing detectable, so a gain is not expected.

**Decision rule.** Primary: pooled development log-loss difference stack_b365_elo minus stack_b365_market. If its paired 95% CI lies entirely below zero, Elo carries information the pre-closing market lacks, and later rating experiments (b2-03) are judged primarily by their added value inside this stack. If the CI includes zero, report no detectable added value; the stack is still kept as the measurement tool for later experiments (a method choice, not a model promotion). Secondary: stack_b365_market minus b365_preclosing_proportional tests market recalibration (CI below zero = recalibration helps). The fitted Elo weight per season is reported from the run log. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| stack_b365_elo | 5700 | 0.9618 | 0.1951 |
| stack_b365_market | 5700 | 0.9616 | 0.1951 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |
| avg_closing_shin | 2280 | 0.9559 | 0.1954 |
| elo_lr | 5700 | 0.9778 | 0.1999 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| stack_b365_elo | b365_preclosing_proportional | 5700 | +0.0015 [+0.0003, +0.0027] | +0.0004 [+0.0000, +0.0007] |
| stack_b365_elo | avg_closing_shin | 2280 | +0.0055 [+0.0023, +0.0086] | +0.0017 [+0.0008, +0.0025] |
| stack_b365_elo | elo_lr | 5700 | -0.0160 [-0.0200, -0.0121] | -0.0048 [-0.0060, -0.0036] |
| stack_b365_market | b365_preclosing_proportional | 5700 | +0.0013 [+0.0001, +0.0024] | +0.0003 [-0.0000, +0.0006] |
| stack_b365_market | avg_closing_shin | 2280 | +0.0055 [+0.0024, +0.0086] | +0.0017 [+0.0008, +0.0026] |
| stack_b365_market | elo_lr | 5700 | -0.0163 [-0.0203, -0.0123] | -0.0049 [-0.0061, -0.0037] |
| stack_b365_elo | stack_b365_market | 5700 | +0.0003 [-0.0001, +0.0006] | +0.0001 [-0.0000, +0.0002] |
| elo_lr | b365_preclosing_proportional | 5700 | +0.0175 [+0.0134, +0.0217] | +0.0052 [+0.0039, +0.0065] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- stack_b365_elo: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- stack_b365_market: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
