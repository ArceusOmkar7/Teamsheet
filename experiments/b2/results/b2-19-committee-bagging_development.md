# b2-19-committee-bagging: Does averaging many score models (a committee) or bootstrap-bagging the production model beat the production score model? (development)

Generated 2026-10-29T15:28:55.099738+00:00 by `python -m experiments.b2_harness b2-19-committee-bagging --stage development`. Registered 2026-10-29 in commit `58df9ba37e`.

**Hypothesis.** User request (29 Oct 2026) after b2-18: use several models and their average, like a random forest. Averaging models whose errors are partly independent lowers variance; b2-18's two-model pool of production and the FotMob xG model was -0.0043 [-0.0094, +0.0005] on development and +0.0005 on the 2025/26 retrospective. A committee of more, differently built members may average out more noise. Bagging (refitting on bootstrap resamples and averaging) mainly helps high-variance learners such as trees; the production score model is a low-variance Poisson GLM on two covariates trained on about 7,000 matches, so bagging is expected to change it very little.

**Decision rule.** Primary: committee_linear, committee_geometric and bagged_production_50 each minus odds_elo_poisson_sot_elo (production), pooled development log loss. These folds and the retrospective have been inspected in b2-17 and b2-18, and the committee members were registered there, so no result here changes production on its own: a candidate whose CI lies entirely below zero becomes a candidate for a separate pre-registered prospective check on 2026/27 matches, agreed with the user. Otherwise production is unchanged and the averaging line is closed. Secondary (descriptive): each candidate minus pool_linear_production_fm_xg (does a larger committee beat the two-model pool?) and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| committee_linear | 1140 | 0.9557 | 0.1956 |
| committee_geometric | 1140 | 0.9558 | 0.1956 |
| bagged_production_50 | 1140 | 0.9565 | 0.1960 |
| odds_elo_poisson_sot_elo | 1140 | 0.9565 | 0.1960 |
| pool_linear_production_fm_xg | 1140 | 0.9522 | 0.1945 |
| b365_preclosing_proportional | 1140 | 0.9487 | 0.1934 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| committee_linear | odds_elo_poisson_sot_elo | 1140 | -0.0008 [-0.0066, +0.0051] | -0.0004 [-0.0024, +0.0015] |
| committee_linear | pool_linear_production_fm_xg | 1140 | +0.0035 [+0.0007, +0.0063] | +0.0011 [+0.0002, +0.0019] |
| committee_linear | b365_preclosing_proportional | 1140 | +0.0070 [-0.0004, +0.0145] | +0.0022 [-0.0001, +0.0046] |
| committee_geometric | odds_elo_poisson_sot_elo | 1140 | -0.0007 [-0.0065, +0.0052] | -0.0004 [-0.0023, +0.0016] |
| committee_geometric | pool_linear_production_fm_xg | 1140 | +0.0036 [+0.0007, +0.0065] | +0.0011 [+0.0002, +0.0020] |
| committee_geometric | b365_preclosing_proportional | 1140 | +0.0071 [-0.0004, +0.0147] | +0.0022 [-0.0001, +0.0046] |
| bagged_production_50 | odds_elo_poisson_sot_elo | 1140 | -0.0001 [-0.0002, +0.0001] | -0.0000 [-0.0001, +0.0000] |
| bagged_production_50 | pool_linear_production_fm_xg | 1140 | +0.0042 [-0.0006, +0.0093] | +0.0014 [-0.0003, +0.0032] |
| bagged_production_50 | b365_preclosing_proportional | 1140 | +0.0077 [+0.0014, +0.0143] | +0.0026 [+0.0006, +0.0046] |
| committee_linear | committee_geometric | 1140 | -0.0001 [-0.0004, +0.0001] | -0.0000 [-0.0001, +0.0000] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- committee_linear: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- committee_geometric: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- bagged_production_50: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
