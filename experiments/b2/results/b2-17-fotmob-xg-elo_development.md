# b2-17-fotmob-xg-elo: Do FotMob xG or xG-on-target ratings add to the production score model? (development)

Generated 2026-10-29T14:48:18.482908+00:00 by `python -m experiments.b2_harness b2-17-fotmob-xg-elo --stage development`. Registered 2026-10-29 in commit `17b0c6da9b`.

**Hypothesis.** User request (29 Oct 2026): train with the richer FotMob data, FotMob xG and xGOT ratings first. xG predicts future performance better than results (grade B, docs/domain_knowledge.md section 2), but b2-05 found an Understat xG Elo adds nothing to the odds Elo (-0.0006 [-0.0026, +0.0014]), while b2-16 found a shots-on-target Elo adds a little (-0.0013 [-0.0025, -0.0001]) and became production. xG on target (xGOT) prices where a shot was placed, which neither xG nor shot counts carry, so it is the more plausible addition. A gain is uncertain and likely small, and the short window makes it hard to detect.

**Decision rule.** Primary, per candidate: pooled development log-loss difference odds_sot_fm_xg_elo_poisson minus odds_sot_elo_poisson_from_2021, and odds_sot_fm_xgot_elo_poisson minus odds_sot_elo_poisson_from_2021. A candidate is proposed for production (a separate step agreed with the user: live FotMob ratings, refit, benchmark rerun) only if its CI lies entirely below zero and its point estimate against odds_elo_poisson_sot_elo (the production model, trained from 2007/08) is also below zero, since adopting it would shorten production's training window. If both qualify, the one with the lower pooled log loss. Otherwise production is unchanged. Secondary (descriptive): fm_xg_elo_poisson and fm_xgot_elo_poisson minus odds_sot_elo_poisson_from_2021 and against each other; every candidate minus odds_elo_poisson_sot_elo and b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_sot_fm_xg_elo_poisson | 1140 | 0.9613 | 0.1973 |
| odds_sot_fm_xgot_elo_poisson | 1140 | 0.9649 | 0.1984 |
| fm_xg_elo_poisson | 1140 | 0.9544 | 0.1950 |
| fm_xgot_elo_poisson | 1140 | 0.9654 | 0.1985 |
| odds_sot_elo_poisson_from_2021 | 1140 | 0.9634 | 0.1980 |
| odds_elo_poisson_sot_elo | 1140 | 0.9565 | 0.1960 |
| b365_preclosing_proportional | 1140 | 0.9487 | 0.1934 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_sot_fm_xg_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0021 [-0.0092, +0.0051] | -0.0007 [-0.0029, +0.0016] |
| odds_sot_fm_xg_elo_poisson | odds_elo_poisson_sot_elo | 1140 | +0.0048 [-0.0041, +0.0134] | +0.0013 [-0.0017, +0.0042] |
| odds_sot_fm_xg_elo_poisson | b365_preclosing_proportional | 1140 | +0.0126 [+0.0025, +0.0230] | +0.0039 [+0.0007, +0.0072] |
| odds_sot_fm_xgot_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | +0.0015 [+0.0002, +0.0029] | +0.0004 [+0.0000, +0.0008] |
| odds_sot_fm_xgot_elo_poisson | odds_elo_poisson_sot_elo | 1140 | +0.0084 [+0.0020, +0.0149] | +0.0024 [+0.0004, +0.0046] |
| odds_sot_fm_xgot_elo_poisson | b365_preclosing_proportional | 1140 | +0.0162 [+0.0081, +0.0250] | +0.0050 [+0.0024, +0.0078] |
| fm_xg_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0090 [-0.0195, +0.0015] | -0.0029 [-0.0064, +0.0005] |
| fm_xg_elo_poisson | odds_elo_poisson_sot_elo | 1140 | -0.0021 [-0.0122, +0.0075] | -0.0009 [-0.0043, +0.0023] |
| fm_xg_elo_poisson | b365_preclosing_proportional | 1140 | +0.0057 [-0.0051, +0.0164] | +0.0017 [-0.0016, +0.0050] |
| fm_xgot_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | +0.0021 [-0.0071, +0.0114] | +0.0006 [-0.0024, +0.0035] |
| fm_xgot_elo_poisson | odds_elo_poisson_sot_elo | 1140 | +0.0089 [-0.0012, +0.0193] | +0.0026 [-0.0007, +0.0059] |
| fm_xgot_elo_poisson | b365_preclosing_proportional | 1140 | +0.0167 [+0.0064, +0.0271] | +0.0052 [+0.0019, +0.0085] |
| fm_xg_elo_poisson | fm_xgot_elo_poisson | 1140 | -0.0110 [-0.0190, -0.0028] | -0.0035 [-0.0061, -0.0008] |
| fm_xg_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0090 [-0.0195, +0.0015] | -0.0029 [-0.0064, +0.0005] |
| fm_xgot_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | +0.0021 [-0.0071, +0.0114] | +0.0006 [-0.0024, +0.0035] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_sot_fm_xg_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_sot_fm_xgot_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- fm_xg_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- fm_xgot_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
