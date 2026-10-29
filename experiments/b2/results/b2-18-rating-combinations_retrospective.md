# b2-18-rating-combinations: Do fixed combinations of the odds Elo, the shots-on-target Elo and the FotMob ratings beat the production score model? (retrospective)

Generated 2026-10-29T15:05:32.600001+00:00 by `python -m experiments.b2_harness b2-18-rating-combinations --stage retrospective`. Registered 2026-10-29 in commit `70c45b4f73`.

**Hypothesis.** User request (29 Oct 2026) after b2-17: combine the main Elo, FotMob xG and FotMob xGOT in a formula or weighted sum, and look for other strong signals. In b2-17 adding a FotMob rating as a third fitted covariate on the short 2021/22+ window added nothing, while the FotMob xG rating alone looked strong on development (0.9544) but not on the retrospective. Combinations with no fitted weights (one combined rating, an equal-weight average of standardised ratings, or an equal-weight average of two models' probabilities) spend no extra parameters, so they may keep each signal's information without the estimation noise. Non-penalty xG removes penalties, which FotMob values at a constant 0.788 xG each, from the xG rating. Any gain is expected to be small.

**Decision rule.** Primary: the five pooled development log-loss differences above (the three 2021/22-trained combinations against the production covariates on the same window; the two pools against the production model itself). These combinations were designed after b2-17's development and retrospective results were seen, so neither stage is a clean holdout for them. No candidate changes production on this experiment alone: one whose CI lies entirely below zero, and whose point estimate against odds_elo_poisson_sot_elo is also below zero, becomes a candidate for a separate pre-registered prospective check on 2026/27 matches, agreed with the user, before any production change. If none qualifies, production is unchanged and the combination line is closed. Secondary (descriptive): fm_npxg_elo_poisson against fm_xg_elo_poisson (does removing penalties help the FotMob rating?); every candidate against b365_preclosing_proportional and fm_xg_elo_poisson. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| composite_elo_poisson | 380 | 1.0245 | 0.2082 |
| rating_mean_poisson | 380 | 1.0223 | 0.2076 |
| odds_sot_fm_npxg_elo_poisson | 380 | 1.0253 | 0.2086 |
| pool_linear_production_fm_xg | 380 | 1.0208 | 0.2073 |
| pool_geometric_production_fm_xg | 380 | 1.0206 | 0.2073 |
| fm_npxg_elo_poisson | 380 | 1.0280 | 0.2095 |
| odds_sot_elo_poisson_from_2021 | 380 | 1.0225 | 0.2077 |
| odds_elo_poisson_sot_elo | 380 | 1.0201 | 0.2072 |
| fm_xg_elo_poisson | 380 | 1.0265 | 0.2091 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| composite_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0020 [-0.0046, +0.0090] | +0.0006 [-0.0017, +0.0029] |
| composite_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0044 [-0.0058, +0.0137] | +0.0010 [-0.0021, +0.0041] |
| composite_elo_poisson | fm_xg_elo_poisson | 380 | -0.0020 [-0.0096, +0.0057] | -0.0008 [-0.0034, +0.0018] |
| composite_elo_poisson | b365_preclosing_proportional | 380 | +0.0060 [-0.0065, +0.0187] | +0.0025 [-0.0017, +0.0069] |
| rating_mean_poisson | odds_sot_elo_poisson_from_2021 | 380 | -0.0002 [-0.0047, +0.0044] | -0.0001 [-0.0016, +0.0015] |
| rating_mean_poisson | odds_elo_poisson_sot_elo | 380 | +0.0022 [-0.0067, +0.0102] | +0.0004 [-0.0023, +0.0030] |
| rating_mean_poisson | fm_xg_elo_poisson | 380 | -0.0042 [-0.0127, +0.0042] | -0.0015 [-0.0043, +0.0014] |
| rating_mean_poisson | b365_preclosing_proportional | 380 | +0.0038 [-0.0083, +0.0160] | +0.0019 [-0.0021, +0.0059] |
| odds_sot_fm_npxg_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0027 [-0.0072, +0.0135] | +0.0010 [-0.0024, +0.0046] |
| odds_sot_fm_npxg_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0052 [-0.0071, +0.0172] | +0.0014 [-0.0025, +0.0056] |
| odds_sot_fm_npxg_elo_poisson | fm_xg_elo_poisson | 380 | -0.0013 [-0.0063, +0.0040] | -0.0004 [-0.0022, +0.0014] |
| odds_sot_fm_npxg_elo_poisson | b365_preclosing_proportional | 380 | +0.0067 [-0.0044, +0.0188] | +0.0029 [-0.0009, +0.0070] |
| pool_linear_production_fm_xg | odds_sot_elo_poisson_from_2021 | 380 | -0.0017 [-0.0079, +0.0045] | -0.0004 [-0.0024, +0.0016] |
| pool_linear_production_fm_xg | odds_elo_poisson_sot_elo | 380 | +0.0007 [-0.0066, +0.0075] | +0.0000 [-0.0023, +0.0023] |
| pool_linear_production_fm_xg | fm_xg_elo_poisson | 380 | -0.0057 [-0.0123, +0.0011] | -0.0018 [-0.0041, +0.0005] |
| pool_linear_production_fm_xg | b365_preclosing_proportional | 380 | +0.0022 [-0.0088, +0.0132] | +0.0015 [-0.0020, +0.0051] |
| pool_geometric_production_fm_xg | odds_sot_elo_poisson_from_2021 | 380 | -0.0019 [-0.0079, +0.0043] | -0.0004 [-0.0024, +0.0016] |
| pool_geometric_production_fm_xg | odds_elo_poisson_sot_elo | 380 | +0.0005 [-0.0066, +0.0072] | +0.0000 [-0.0023, +0.0022] |
| pool_geometric_production_fm_xg | fm_xg_elo_poisson | 380 | -0.0059 [-0.0126, +0.0011] | -0.0018 [-0.0041, +0.0005] |
| pool_geometric_production_fm_xg | b365_preclosing_proportional | 380 | +0.0021 [-0.0090, +0.0131] | +0.0015 [-0.0021, +0.0051] |
| fm_npxg_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0055 [-0.0072, +0.0180] | +0.0018 [-0.0025, +0.0061] |
| fm_npxg_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0079 [-0.0066, +0.0224] | +0.0022 [-0.0024, +0.0071] |
| fm_npxg_elo_poisson | fm_xg_elo_poisson | 380 | +0.0015 [-0.0029, +0.0058] | +0.0004 [-0.0011, +0.0019] |
| fm_npxg_elo_poisson | b365_preclosing_proportional | 380 | +0.0095 [-0.0044, +0.0239] | +0.0037 [-0.0009, +0.0085] |
| fm_npxg_elo_poisson | fm_xg_elo_poisson | 380 | +0.0015 [-0.0029, +0.0058] | +0.0004 [-0.0011, +0.0019] |
| composite_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0044 [-0.0058, +0.0137] | +0.0010 [-0.0021, +0.0041] |
| rating_mean_poisson | odds_elo_poisson_sot_elo | 380 | +0.0022 [-0.0067, +0.0102] | +0.0004 [-0.0023, +0.0030] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
