# b2-01a-devig: De-vig method for market references (development)

Generated 2026-10-27T16:20:03.091361+00:00 by `python -m experiments.b2_harness b2-01a-devig --stage development`. Registered 2026-10-27 in commit `5b2d9c5870`.

**Hypothesis.** Shin and power (Buchdahl 'logarithmic') de-vigging give lower log loss than proportional normalisation for Bet365 and market-average odds, pre-closing and closing (docs/domain_knowledge.md section 1, Buchdahl grade A, Strumbelj grade C). The Phase B Elo logit is scored alongside as a fixed, non-market yardstick.

**Decision rule.** Per odds source (Bet365 pre-closing, Bet365 closing, average pre-closing, average closing), the de-vig method with the lowest pooled development log loss becomes the default for every later B2 reference and odds-derived feature. A method counts as better than proportional only if the paired log-loss 95% CI excludes zero; if no method clears that bar, keep the lowest-log-loss method anyway (the choice is a correctness default, not a promotion) and report the difference as not detectable. The 2025/26 retrospective is descriptive only and cannot change the choice.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| elo_lr | 5700 | 0.9778 | 0.1999 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |
| b365_preclosing_power | 5700 | 0.9604 | 0.1948 |
| b365_preclosing_shin | 5700 | 0.9604 | 0.1948 |
| b365_closing_proportional | 2280 | 0.9559 | 0.1955 |
| b365_closing_power | 2280 | 0.9560 | 0.1955 |
| b365_closing_shin | 2280 | 0.9559 | 0.1954 |
| avg_preclosing_proportional | 2280 | 0.9597 | 0.1969 |
| avg_preclosing_power | 2280 | 0.9599 | 0.1969 |
| avg_preclosing_shin | 2280 | 0.9598 | 0.1969 |
| avg_closing_proportional | 2280 | 0.9559 | 0.1955 |
| avg_closing_power | 2280 | 0.9559 | 0.1954 |
| avg_closing_shin | 2280 | 0.9559 | 0.1954 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| elo_lr | b365_preclosing_proportional | 5700 | +0.0175 [+0.0134, +0.0217] | +0.0052 [+0.0039, +0.0065] |
| elo_lr | b365_preclosing_power | 5700 | +0.0175 [+0.0133, +0.0219] | +0.0052 [+0.0039, +0.0065] |
| elo_lr | b365_preclosing_shin | 5700 | +0.0175 [+0.0133, +0.0217] | +0.0052 [+0.0039, +0.0065] |
| elo_lr | b365_closing_proportional | 2280 | +0.0240 [+0.0167, +0.0313] | +0.0075 [+0.0052, +0.0097] |
| elo_lr | b365_closing_power | 2280 | +0.0238 [+0.0160, +0.0314] | +0.0075 [+0.0051, +0.0098] |
| elo_lr | b365_closing_shin | 2280 | +0.0239 [+0.0163, +0.0314] | +0.0075 [+0.0052, +0.0098] |
| elo_lr | avg_preclosing_proportional | 2280 | +0.0201 [+0.0137, +0.0267] | +0.0061 [+0.0040, +0.0081] |
| elo_lr | avg_preclosing_power | 2280 | +0.0200 [+0.0132, +0.0267] | +0.0060 [+0.0040, +0.0081] |
| elo_lr | avg_preclosing_shin | 2280 | +0.0200 [+0.0134, +0.0267] | +0.0061 [+0.0040, +0.0081] |
| elo_lr | avg_closing_proportional | 2280 | +0.0239 [+0.0168, +0.0312] | +0.0075 [+0.0052, +0.0097] |
| elo_lr | avg_closing_power | 2280 | +0.0239 [+0.0165, +0.0313] | +0.0075 [+0.0052, +0.0097] |
| elo_lr | avg_closing_shin | 2280 | +0.0239 [+0.0167, +0.0312] | +0.0075 [+0.0052, +0.0097] |
| b365_preclosing_shin | b365_preclosing_proportional | 5700 | +0.0001 [-0.0005, +0.0006] | -0.0000 [-0.0001, +0.0001] |
| b365_preclosing_power | b365_preclosing_proportional | 5700 | +0.0000 [-0.0007, +0.0008] | +0.0000 [-0.0002, +0.0002] |
| b365_closing_shin | b365_closing_proportional | 2280 | +0.0000 [-0.0009, +0.0011] | -0.0000 [-0.0002, +0.0002] |
| b365_closing_power | b365_closing_proportional | 2280 | +0.0002 [-0.0012, +0.0016] | -0.0000 [-0.0003, +0.0003] |
| avg_preclosing_shin | avg_preclosing_proportional | 2280 | +0.0001 [-0.0006, +0.0008] | +0.0000 [-0.0002, +0.0002] |
| avg_preclosing_power | avg_preclosing_proportional | 2280 | +0.0001 [-0.0008, +0.0011] | +0.0000 [-0.0002, +0.0003] |
| avg_closing_shin | avg_closing_proportional | 2280 | -0.0000 [-0.0007, +0.0007] | -0.0000 [-0.0002, +0.0001] |
| avg_closing_power | avg_closing_proportional | 2280 | +0.0000 [-0.0010, +0.0010] | -0.0000 [-0.0002, +0.0002] |
| b365_preclosing_shin | b365_preclosing_power | 5700 | +0.0000 [-0.0002, +0.0003] | -0.0000 [-0.0001, +0.0000] |
| avg_closing_shin | avg_closing_power | 2280 | -0.0000 [-0.0004, +0.0003] | -0.0000 [-0.0001, +0.0001] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- elo_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
