# b2-19-committee-bagging: Does averaging many score models (a committee) or bootstrap-bagging the production model beat the production score model? (retrospective)

Generated 2026-10-29T15:32:13.300987+00:00 by `python -m experiments.b2_harness b2-19-committee-bagging --stage retrospective`. Registered 2026-10-29 in commit `58df9ba37e`.

**Hypothesis.** User request (29 Oct 2026) after b2-18: use several models and their average, like a random forest. Averaging models whose errors are partly independent lowers variance; b2-18's two-model pool of production and the FotMob xG model was -0.0043 [-0.0094, +0.0005] on development and +0.0005 on the 2025/26 retrospective. A committee of more, differently built members may average out more noise. Bagging (refitting on bootstrap resamples and averaging) mainly helps high-variance learners such as trees; the production score model is a low-variance Poisson GLM on two covariates trained on about 7,000 matches, so bagging is expected to change it very little.

**Decision rule.** Primary: committee_linear, committee_geometric and bagged_production_50 each minus odds_elo_poisson_sot_elo (production), pooled development log loss. These folds and the retrospective have been inspected in b2-17 and b2-18, and the committee members were registered there, so no result here changes production on its own: a candidate whose CI lies entirely below zero becomes a candidate for a separate pre-registered prospective check on 2026/27 matches, agreed with the user. Otherwise production is unchanged and the averaging line is closed. Secondary (descriptive): each candidate minus pool_linear_production_fm_xg (does a larger committee beat the two-model pool?) and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| committee_linear | 380 | 1.0236 | 0.2080 |
| committee_geometric | 380 | 1.0235 | 0.2080 |
| bagged_production_50 | 380 | 1.0199 | 0.2072 |
| odds_elo_poisson_sot_elo | 380 | 1.0201 | 0.2072 |
| pool_linear_production_fm_xg | 380 | 1.0208 | 0.2073 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| committee_linear | odds_elo_poisson_sot_elo | 380 | +0.0035 [-0.0053, +0.0116] | +0.0008 [-0.0018, +0.0035] |
| committee_linear | pool_linear_production_fm_xg | 380 | +0.0028 [-0.0002, +0.0057] | +0.0008 [-0.0002, +0.0017] |
| committee_linear | b365_preclosing_proportional | 380 | +0.0050 [-0.0064, +0.0165] | +0.0023 [-0.0014, +0.0061] |
| committee_geometric | odds_elo_poisson_sot_elo | 380 | +0.0034 [-0.0052, +0.0114] | +0.0008 [-0.0018, +0.0034] |
| committee_geometric | pool_linear_production_fm_xg | 380 | +0.0027 [-0.0003, +0.0057] | +0.0007 [-0.0003, +0.0017] |
| committee_geometric | b365_preclosing_proportional | 380 | +0.0050 [-0.0066, +0.0165] | +0.0023 [-0.0015, +0.0061] |
| bagged_production_50 | odds_elo_poisson_sot_elo | 380 | -0.0002 [-0.0007, +0.0003] | -0.0000 [-0.0001, +0.0000] |
| bagged_production_50 | pool_linear_production_fm_xg | 380 | -0.0009 [-0.0077, +0.0066] | -0.0001 [-0.0023, +0.0022] |
| bagged_production_50 | b365_preclosing_proportional | 380 | +0.0014 [-0.0102, +0.0125] | +0.0015 [-0.0022, +0.0048] |
| committee_linear | committee_geometric | 380 | +0.0001 [-0.0001, +0.0003] | +0.0000 [-0.0000, +0.0001] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
