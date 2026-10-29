# b2-18-rating-combinations: Do fixed combinations of the odds Elo, the shots-on-target Elo and the FotMob ratings beat the production score model? (development)

Generated 2026-10-29T15:03:43.450750+00:00 by `python -m experiments.b2_harness b2-18-rating-combinations --stage development`. Registered 2026-10-29 in commit `70c45b4f73`.

**Hypothesis.** User request (29 Oct 2026) after b2-17: combine the main Elo, FotMob xG and FotMob xGOT in a formula or weighted sum, and look for other strong signals. In b2-17 adding a FotMob rating as a third fitted covariate on the short 2021/22+ window added nothing, while the FotMob xG rating alone looked strong on development (0.9544) but not on the retrospective. Combinations with no fitted weights (one combined rating, an equal-weight average of standardised ratings, or an equal-weight average of two models' probabilities) spend no extra parameters, so they may keep each signal's information without the estimation noise. Non-penalty xG removes penalties, which FotMob values at a constant 0.788 xG each, from the xG rating. Any gain is expected to be small.

**Decision rule.** Primary: the five pooled development log-loss differences above (the three 2021/22-trained combinations against the production covariates on the same window; the two pools against the production model itself). These combinations were designed after b2-17's development and retrospective results were seen, so neither stage is a clean holdout for them. No candidate changes production on this experiment alone: one whose CI lies entirely below zero, and whose point estimate against odds_elo_poisson_sot_elo is also below zero, becomes a candidate for a separate pre-registered prospective check on 2026/27 matches, agreed with the user, before any production change. If none qualifies, production is unchanged and the combination line is closed. Secondary (descriptive): fm_npxg_elo_poisson against fm_xg_elo_poisson (does removing penalties help the FotMob rating?); every candidate against b365_preclosing_proportional and fm_xg_elo_poisson. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| composite_elo_poisson | 1140 | 0.9563 | 0.1958 |
| rating_mean_poisson | 1140 | 0.9548 | 0.1952 |
| odds_sot_fm_npxg_elo_poisson | 1140 | 0.9611 | 0.1970 |
| pool_linear_production_fm_xg | 1140 | 0.9522 | 0.1945 |
| pool_geometric_production_fm_xg | 1140 | 0.9523 | 0.1946 |
| fm_npxg_elo_poisson | 1140 | 0.9560 | 0.1953 |
| odds_sot_elo_poisson_from_2021 | 1140 | 0.9634 | 0.1980 |
| odds_elo_poisson_sot_elo | 1140 | 0.9565 | 0.1960 |
| fm_xg_elo_poisson | 1140 | 0.9544 | 0.1950 |
| b365_preclosing_proportional | 1140 | 0.9487 | 0.1934 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| composite_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0070 [-0.0140, -0.0001] | -0.0022 [-0.0044, -0.0000] |
| composite_elo_poisson | odds_elo_poisson_sot_elo | 1140 | -0.0002 [-0.0068, +0.0068] | -0.0002 [-0.0024, +0.0019] |
| composite_elo_poisson | fm_xg_elo_poisson | 1140 | +0.0019 [-0.0033, +0.0074] | +0.0007 [-0.0010, +0.0025] |
| composite_elo_poisson | b365_preclosing_proportional | 1140 | +0.0076 [-0.0000, +0.0157] | +0.0024 [-0.0000, +0.0049] |
| rating_mean_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0086 [-0.0152, -0.0022] | -0.0027 [-0.0049, -0.0007] |
| rating_mean_poisson | odds_elo_poisson_sot_elo | 1140 | -0.0018 [-0.0077, +0.0044] | -0.0007 [-0.0027, +0.0012] |
| rating_mean_poisson | fm_xg_elo_poisson | 1140 | +0.0004 [-0.0048, +0.0057] | +0.0002 [-0.0015, +0.0020] |
| rating_mean_poisson | b365_preclosing_proportional | 1140 | +0.0060 [-0.0016, +0.0138] | +0.0019 [-0.0005, +0.0044] |
| odds_sot_fm_npxg_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0022 [-0.0090, +0.0043] | -0.0010 [-0.0031, +0.0011] |
| odds_sot_fm_npxg_elo_poisson | odds_elo_poisson_sot_elo | 1140 | +0.0046 [-0.0038, +0.0131] | +0.0010 [-0.0017, +0.0037] |
| odds_sot_fm_npxg_elo_poisson | fm_xg_elo_poisson | 1140 | +0.0067 [+0.0005, +0.0132] | +0.0019 [+0.0000, +0.0040] |
| odds_sot_fm_npxg_elo_poisson | b365_preclosing_proportional | 1140 | +0.0124 [+0.0028, +0.0223] | +0.0036 [+0.0007, +0.0067] |
| pool_linear_production_fm_xg | odds_sot_elo_poisson_from_2021 | 1140 | -0.0111 [-0.0184, -0.0044] | -0.0034 [-0.0058, -0.0013] |
| pool_linear_production_fm_xg | odds_elo_poisson_sot_elo | 1140 | -0.0043 [-0.0094, +0.0005] | -0.0014 [-0.0032, +0.0002] |
| pool_linear_production_fm_xg | fm_xg_elo_poisson | 1140 | -0.0022 [-0.0070, +0.0028] | -0.0005 [-0.0021, +0.0011] |
| pool_linear_production_fm_xg | b365_preclosing_proportional | 1140 | +0.0035 [-0.0037, +0.0107] | +0.0012 [-0.0010, +0.0035] |
| pool_geometric_production_fm_xg | odds_sot_elo_poisson_from_2021 | 1140 | -0.0110 [-0.0183, -0.0042] | -0.0034 [-0.0057, -0.0013] |
| pool_geometric_production_fm_xg | odds_elo_poisson_sot_elo | 1140 | -0.0042 [-0.0094, +0.0006] | -0.0014 [-0.0031, +0.0003] |
| pool_geometric_production_fm_xg | fm_xg_elo_poisson | 1140 | -0.0021 [-0.0069, +0.0028] | -0.0005 [-0.0021, +0.0012] |
| pool_geometric_production_fm_xg | b365_preclosing_proportional | 1140 | +0.0036 [-0.0036, +0.0108] | +0.0012 [-0.0010, +0.0035] |
| fm_npxg_elo_poisson | odds_sot_elo_poisson_from_2021 | 1140 | -0.0074 [-0.0180, +0.0031] | -0.0026 [-0.0061, +0.0007] |
| fm_npxg_elo_poisson | odds_elo_poisson_sot_elo | 1140 | -0.0006 [-0.0105, +0.0094] | -0.0007 [-0.0038, +0.0025] |
| fm_npxg_elo_poisson | fm_xg_elo_poisson | 1140 | +0.0016 [-0.0017, +0.0050] | +0.0003 [-0.0008, +0.0014] |
| fm_npxg_elo_poisson | b365_preclosing_proportional | 1140 | +0.0073 [-0.0035, +0.0185] | +0.0019 [-0.0013, +0.0054] |
| fm_npxg_elo_poisson | fm_xg_elo_poisson | 1140 | +0.0016 [-0.0017, +0.0050] | +0.0003 [-0.0008, +0.0014] |
| composite_elo_poisson | odds_elo_poisson_sot_elo | 1140 | -0.0002 [-0.0068, +0.0068] | -0.0002 [-0.0024, +0.0019] |
| rating_mean_poisson | odds_elo_poisson_sot_elo | 1140 | -0.0018 [-0.0077, +0.0044] | -0.0007 [-0.0027, +0.0012] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- composite_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- rating_mean_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_sot_fm_npxg_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- pool_linear_production_fm_xg: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- pool_geometric_production_fm_xg: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- fm_npxg_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
