# b2-01b-ah-ou: Asian-handicap plus over/under implied 1X2 as the market prior (retrospective)

Generated 2026-10-27T16:57:31.225476+00:00 by `python -m experiments.b2_harness b2-01b-ah-ou --stage retrospective`. Registered 2026-10-27 in commit `dfa5922cca`.

**Hypothesis.** Hegarty & Whelan (2023, UCD WP23/05) find Asian-handicap prices free of the favourite-longshot bias that 1X2 prices show. If so, 1X2 probabilities implied jointly by the AH and over/under 2.5 markets should score better than de-vigged 1X2 odds from the same average-of-bookmakers source at the same time. Prior expectation is weak: b2-01a found that de-vig methods designed to correct that bias change log loss by at most 0.0002.

**Decision rule.** Primary: pooled development log-loss difference ah_ou_dc_pre minus avgmkt_preclosing_proportional (same bookmaker set and timing). If its paired 95% CI lies entirely below zero, AH+O/U (DC) pre-closing becomes the default market prior for b2-02 (market-anchored stack); Bet365 pre-closing stays the canonical bar for the production benchmark. If the CI includes zero, keep de-vigged 1X2 as the prior (simpler, no score-model assumptions) and report no detectable difference. If the CI lies entirely above zero, reject the AH+O/U mapping. Secondary and descriptive only: ah_ou_dc_close vs avg_closing_shin on 2019/20-2024/25; DC vs independent Poisson; all candidates vs Bet365 pre-closing. Comparisons of closing candidates with pre-closing references are produced by the harness's full pairing and are not interpreted. A rho chosen at a grid edge is reported as a limitation. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| ah_ou_dc_pre | 379 | 1.0206 | 0.2074 |
| ah_ou_poisson_pre | 379 | 1.0229 | 0.2074 |
| ah_ou_dc_close | 380 | 1.0116 | 0.2047 |
| ah_ou_poisson_close | 380 | 1.0142 | 0.2047 |
| avgmkt_preclosing_proportional | 380 | 1.0153 | 0.2053 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |
| avg_closing_shin | 380 | 1.0122 | 0.2047 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| ah_ou_dc_pre | avgmkt_preclosing_proportional | 379 | +0.0052 [-0.0018, +0.0175] | +0.0022 [-0.0001, +0.0065] |
| ah_ou_dc_pre | b365_preclosing_proportional | 379 | +0.0019 [-0.0054, +0.0144] | +0.0017 [-0.0005, +0.0059] |
| ah_ou_dc_pre | avg_closing_shin | 379 | +0.0080 [-0.0020, +0.0223] | +0.0027 [-0.0006, +0.0076] |
| ah_ou_poisson_pre | avgmkt_preclosing_proportional | 379 | +0.0075 [-0.0010, +0.0199] | +0.0022 [-0.0001, +0.0065] |
| ah_ou_poisson_pre | b365_preclosing_proportional | 379 | +0.0043 [-0.0043, +0.0165] | +0.0018 [-0.0007, +0.0059] |
| ah_ou_poisson_pre | avg_closing_shin | 379 | +0.0104 [+0.0006, +0.0229] | +0.0027 [-0.0005, +0.0074] |
| ah_ou_dc_close | avgmkt_preclosing_proportional | 380 | -0.0037 [-0.0087, +0.0017] | -0.0006 [-0.0022, +0.0010] |
| ah_ou_dc_close | b365_preclosing_proportional | 380 | -0.0069 [-0.0118, -0.0018] | -0.0011 [-0.0027, +0.0006] |
| ah_ou_dc_close | avg_closing_shin | 380 | -0.0006 [-0.0027, +0.0015] | -0.0000 [-0.0004, +0.0004] |
| ah_ou_poisson_close | avgmkt_preclosing_proportional | 380 | -0.0011 [-0.0093, +0.0075] | -0.0006 [-0.0024, +0.0013] |
| ah_ou_poisson_close | b365_preclosing_proportional | 380 | -0.0044 [-0.0125, +0.0039] | -0.0011 [-0.0029, +0.0009] |
| ah_ou_poisson_close | avg_closing_shin | 380 | +0.0020 [-0.0038, +0.0079] | -0.0000 [-0.0008, +0.0008] |
| ah_ou_dc_pre | ah_ou_poisson_pre | 379 | -0.0023 [-0.0076, +0.0032] | -0.0000 [-0.0006, +0.0006] |
| ah_ou_dc_close | ah_ou_poisson_close | 380 | -0.0026 [-0.0078, +0.0029] | -0.0000 [-0.0006, +0.0006] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
