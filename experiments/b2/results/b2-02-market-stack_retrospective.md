# b2-02-market-stack: Market-anchored stack: does Elo add information to pre-closing odds? (retrospective)

Generated 2026-10-27T17:19:53.166320+00:00 by `python -m experiments.b2_harness b2-02-market-stack --stage retrospective`. Registered 2026-10-27 in commit `b9ceea1d88`.

**Hypothesis.** Pre-match odds carry more information than result-based Elo (Wunderlich & Memmert 2018, grade A), so Elo should add little or nothing once de-vigged Bet365 pre-closing probabilities are in the forecast. Separately, a market-only recalibration (free market weight and outcome intercepts) tests whether the pre-closing market is miscalibrated in a way a two-parameter correction can fix; b2-01a/b found de-vig and AH corrections change nothing detectable, so a gain is not expected.

**Decision rule.** Primary: pooled development log-loss difference stack_b365_elo minus stack_b365_market. If its paired 95% CI lies entirely below zero, Elo carries information the pre-closing market lacks, and later rating experiments (b2-03) are judged primarily by their added value inside this stack. If the CI includes zero, report no detectable added value; the stack is still kept as the measurement tool for later experiments (a method choice, not a model promotion). Secondary: stack_b365_market minus b365_preclosing_proportional tests market recalibration (CI below zero = recalibration helps). The fitted Elo weight per season is reported from the run log. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| stack_b365_elo | 380 | 1.0195 | 0.2059 |
| stack_b365_market | 380 | 1.0194 | 0.2060 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |
| avg_closing_shin | 380 | 1.0122 | 0.2047 |
| elo_lr | 380 | 1.0278 | 0.2096 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| stack_b365_elo | b365_preclosing_proportional | 380 | +0.0010 [-0.0014, +0.0031] | +0.0002 [-0.0005, +0.0008] |
| stack_b365_elo | avg_closing_shin | 380 | +0.0073 [+0.0025, +0.0124] | +0.0012 [-0.0004, +0.0029] |
| stack_b365_elo | elo_lr | 380 | -0.0083 [-0.0248, +0.0074] | -0.0037 [-0.0089, +0.0016] |
| stack_b365_market | b365_preclosing_proportional | 380 | +0.0008 [-0.0010, +0.0025] | +0.0002 [-0.0003, +0.0007] |
| stack_b365_market | avg_closing_shin | 380 | +0.0072 [+0.0026, +0.0119] | +0.0012 [-0.0003, +0.0028] |
| stack_b365_market | elo_lr | 380 | -0.0084 [-0.0239, +0.0063] | -0.0037 [-0.0085, +0.0013] |
| stack_b365_elo | stack_b365_market | 380 | +0.0002 [-0.0009, +0.0011] | -0.0000 [-0.0004, +0.0003] |
| elo_lr | b365_preclosing_proportional | 380 | +0.0093 [-0.0052, +0.0241] | +0.0039 [-0.0010, +0.0086] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
