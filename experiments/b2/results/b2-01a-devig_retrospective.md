# b2-01a-devig: De-vig method for market references (retrospective)

Generated 2026-10-27T16:20:10.417311+00:00 by `python -m experiments.b2_harness b2-01a-devig --stage retrospective`. Registered 2026-10-27 in commit `5b2d9c5870`.

**Hypothesis.** Shin and power (Buchdahl 'logarithmic') de-vigging give lower log loss than proportional normalisation for Bet365 and market-average odds, pre-closing and closing (docs/domain_knowledge.md section 1, Buchdahl grade A, Strumbelj grade C). The Phase B Elo logit is scored alongside as a fixed, non-market yardstick.

**Decision rule.** Per odds source (Bet365 pre-closing, Bet365 closing, average pre-closing, average closing), the de-vig method with the lowest pooled development log loss becomes the default for every later B2 reference and odds-derived feature. A method counts as better than proportional only if the paired log-loss 95% CI excludes zero; if no method clears that bar, keep the lowest-log-loss method anyway (the choice is a correctness default, not a promotion) and report the difference as not detectable. The 2025/26 retrospective is descriptive only and cannot change the choice.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| elo_lr | 380 | 1.0278 | 0.2096 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |
| b365_preclosing_power | 380 | 1.0199 | 0.2061 |
| b365_preclosing_shin | 380 | 1.0194 | 0.2060 |
| b365_closing_proportional | 380 | 1.0131 | 0.2046 |
| b365_closing_power | 380 | 1.0142 | 0.2050 |
| b365_closing_shin | 380 | 1.0137 | 0.2048 |
| avg_preclosing_proportional | 380 | 1.0153 | 0.2053 |
| avg_preclosing_power | 380 | 1.0167 | 0.2057 |
| avg_preclosing_shin | 380 | 1.0160 | 0.2056 |
| avg_closing_proportional | 380 | 1.0118 | 0.2045 |
| avg_closing_power | 380 | 1.0128 | 0.2048 |
| avg_closing_shin | 380 | 1.0122 | 0.2047 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| elo_lr | b365_preclosing_proportional | 380 | +0.0093 [-0.0052, +0.0241] | +0.0039 [-0.0010, +0.0086] |
| elo_lr | b365_preclosing_power | 380 | +0.0079 [-0.0077, +0.0238] | +0.0035 [-0.0016, +0.0086] |
| elo_lr | b365_preclosing_shin | 380 | +0.0085 [-0.0066, +0.0242] | +0.0037 [-0.0014, +0.0086] |
| elo_lr | b365_closing_proportional | 380 | +0.0147 [+0.0008, +0.0301] | +0.0050 [+0.0005, +0.0100] |
| elo_lr | b365_closing_power | 380 | +0.0136 [-0.0017, +0.0298] | +0.0047 [-0.0001, +0.0097] |
| elo_lr | b365_closing_shin | 380 | +0.0141 [-0.0006, +0.0301] | +0.0048 [+0.0002, +0.0099] |
| elo_lr | avg_preclosing_proportional | 380 | +0.0126 [-0.0013, +0.0270] | +0.0044 [-0.0004, +0.0091] |
| elo_lr | avg_preclosing_power | 380 | +0.0111 [-0.0041, +0.0266] | +0.0039 [-0.0011, +0.0088] |
| elo_lr | avg_preclosing_shin | 380 | +0.0118 [-0.0029, +0.0268] | +0.0041 [-0.0008, +0.0089] |
| elo_lr | avg_closing_proportional | 380 | +0.0160 [+0.0026, +0.0305] | +0.0052 [+0.0006, +0.0099] |
| elo_lr | avg_closing_power | 380 | +0.0150 [+0.0003, +0.0307] | +0.0048 [+0.0000, +0.0098] |
| elo_lr | avg_closing_shin | 380 | +0.0156 [+0.0015, +0.0310] | +0.0049 [+0.0002, +0.0099] |
| b365_preclosing_shin | b365_preclosing_proportional | 380 | +0.0008 [-0.0011, +0.0027] | +0.0002 [-0.0003, +0.0008] |
| b365_preclosing_power | b365_preclosing_proportional | 380 | +0.0014 [-0.0015, +0.0043] | +0.0004 [-0.0004, +0.0012] |
| b365_closing_shin | b365_closing_proportional | 380 | +0.0005 [-0.0014, +0.0024] | +0.0002 [-0.0003, +0.0007] |
| b365_closing_power | b365_closing_proportional | 380 | +0.0011 [-0.0019, +0.0040] | +0.0003 [-0.0004, +0.0011] |
| avg_preclosing_shin | avg_preclosing_proportional | 380 | +0.0008 [-0.0012, +0.0027] | +0.0003 [-0.0003, +0.0008] |
| avg_preclosing_power | avg_preclosing_proportional | 380 | +0.0015 [-0.0015, +0.0044] | +0.0004 [-0.0004, +0.0012] |
| avg_closing_shin | avg_closing_proportional | 380 | +0.0004 [-0.0014, +0.0023] | +0.0002 [-0.0003, +0.0007] |
| avg_closing_power | avg_closing_proportional | 380 | +0.0010 [-0.0019, +0.0039] | +0.0003 [-0.0004, +0.0011] |
| b365_preclosing_shin | b365_preclosing_power | 380 | -0.0006 [-0.0017, +0.0005] | -0.0001 [-0.0004, +0.0001] |
| avg_closing_shin | avg_closing_power | 380 | -0.0006 [-0.0017, +0.0005] | -0.0001 [-0.0004, +0.0001] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
