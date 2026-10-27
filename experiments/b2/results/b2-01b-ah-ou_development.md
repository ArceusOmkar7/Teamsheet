# b2-01b-ah-ou: Asian-handicap plus over/under implied 1X2 as the market prior (development)

Generated 2026-10-27T16:45:28.301640+00:00 by `python -m experiments.b2_harness b2-01b-ah-ou --stage development`. Registered 2026-10-27 in commit `dfa5922cca`.

**Hypothesis.** Hegarty & Whelan (2023, UCD WP23/05) find Asian-handicap prices free of the favourite-longshot bias that 1X2 prices show. If so, 1X2 probabilities implied jointly by the AH and over/under 2.5 markets should score better than de-vigged 1X2 odds from the same average-of-bookmakers source at the same time. Prior expectation is weak: b2-01a found that de-vig methods designed to correct that bias change log loss by at most 0.0002.

**Decision rule.** Primary: pooled development log-loss difference ah_ou_dc_pre minus avgmkt_preclosing_proportional (same bookmaker set and timing). If its paired 95% CI lies entirely below zero, AH+O/U (DC) pre-closing becomes the default market prior for b2-02 (market-anchored stack); Bet365 pre-closing stays the canonical bar for the production benchmark. If the CI includes zero, keep de-vigged 1X2 as the prior (simpler, no score-model assumptions) and report no detectable difference. If the CI lies entirely above zero, reject the AH+O/U mapping. Secondary and descriptive only: ah_ou_dc_close vs avg_closing_shin on 2019/20-2024/25; DC vs independent Poisson; all candidates vs Bet365 pre-closing. Comparisons of closing candidates with pre-closing references are produced by the harness's full pairing and are not interpreted. A rho chosen at a grid edge is reported as a limitation. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| ah_ou_dc_pre | 5690 | 0.9606 | 0.1949 |
| ah_ou_poisson_pre | 5690 | 0.9612 | 0.1950 |
| ah_ou_dc_close | 2280 | 0.9562 | 0.1955 |
| ah_ou_poisson_close | 2280 | 0.9564 | 0.1955 |
| avgmkt_preclosing_proportional | 5700 | 0.9599 | 0.1948 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |
| avg_closing_shin | 2280 | 0.9559 | 0.1954 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| ah_ou_dc_pre | avgmkt_preclosing_proportional | 5690 | +0.0006 [-0.0003, +0.0017] | +0.0001 [-0.0001, +0.0004] |
| ah_ou_dc_pre | b365_preclosing_proportional | 5690 | +0.0002 [-0.0009, +0.0014] | +0.0001 [-0.0002, +0.0004] |
| ah_ou_dc_pre | avg_closing_shin | 2280 | +0.0040 [+0.0014, +0.0067] | +0.0014 [+0.0006, +0.0022] |
| ah_ou_poisson_pre | avgmkt_preclosing_proportional | 5690 | +0.0011 [-0.0004, +0.0027] | +0.0002 [-0.0001, +0.0005] |
| ah_ou_poisson_pre | b365_preclosing_proportional | 5690 | +0.0007 [-0.0009, +0.0024] | +0.0002 [-0.0001, +0.0005] |
| ah_ou_poisson_pre | avg_closing_shin | 2280 | +0.0040 [+0.0006, +0.0074] | +0.0014 [+0.0006, +0.0023] |
| ah_ou_dc_close | avgmkt_preclosing_proportional | 2280 | -0.0035 [-0.0064, -0.0006] | -0.0014 [-0.0022, -0.0006] |
| ah_ou_dc_close | b365_preclosing_proportional | 2280 | -0.0044 [-0.0075, -0.0013] | -0.0015 [-0.0023, -0.0006] |
| ah_ou_dc_close | avg_closing_shin | 2280 | +0.0003 [-0.0006, +0.0011] | +0.0000 [-0.0001, +0.0002] |
| ah_ou_poisson_close | avgmkt_preclosing_proportional | 2280 | -0.0033 [-0.0063, -0.0002] | -0.0013 [-0.0021, -0.0005] |
| ah_ou_poisson_close | b365_preclosing_proportional | 2280 | -0.0042 [-0.0072, -0.0009] | -0.0014 [-0.0023, -0.0005] |
| ah_ou_poisson_close | avg_closing_shin | 2280 | +0.0005 [-0.0015, +0.0025] | +0.0001 [-0.0002, +0.0003] |
| ah_ou_dc_pre | ah_ou_poisson_pre | 5690 | -0.0006 [-0.0020, +0.0008] | -0.0001 [-0.0003, +0.0001] |
| ah_ou_dc_close | ah_ou_poisson_close | 2280 | -0.0002 [-0.0021, +0.0017] | -0.0001 [-0.0003, +0.0001] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- ah_ou_dc_pre: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- ah_ou_poisson_pre: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- ah_ou_dc_close: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- ah_ou_poisson_close: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
