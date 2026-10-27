# b2-07-production-odds-elo: Should odds-derived Elo replace the result Elo in the production feature set? (development)

Generated 2026-10-27T18:38:15.773107+00:00 by `python -m experiments.b2_harness b2-07-production-odds-elo --stage development`. Registered 2026-10-28 in commit `b36d46532f`.

**Hypothesis.** b2-03 found the odds-derived Elo 0.0066 better than a goal-margin Elo as a single covariate, and b2-06 found a logit on odds Elo alone 0.029 better than the production GBDT ensemble on its 61 features (2021/22-2024/25). Swapping the production goal-margin Elo for the odds Elo inside the production recipe should therefore lower its log loss.

**Decision rule.** Primary: pooled development log-loss difference gbdt_odds_elo_swap minus gbdt_ensemble. If its paired 95% CI lies entirely below zero, the odds Elo replaces the goal-margin Elo in the production feature set (the production retrain, live odds-Elo pipeline and benchmark update are a separate step agreed with the user). If the CI includes zero, the production features are unchanged. Secondary (descriptive, they do not change production by themselves): gbdt_odds_elo_plus minus gbdt_ensemble; each candidate minus odds_elo_lr and minus odds_elo_lr_from_2020 (does the 61-feature set add anything to the odds Elo?); odds_elo_lr minus odds_elo_lr_from_2020 (value of the longer history). If odds_elo_lr beats every ensemble variant with a CI entirely below zero, that is recorded as evidence for a separate pre-registered comparison of the odds-Elo logit as the production match model. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| gbdt_odds_elo_swap | 1520 | 0.9783 | 0.2017 |
| gbdt_odds_elo_plus | 1520 | 0.9784 | 0.2015 |
| gbdt_ensemble | 1520 | 0.9850 | 0.2038 |
| odds_elo_lr | 1520 | 0.9557 | 0.1956 |
| odds_elo_lr_from_2020 | 1520 | 0.9650 | 0.1981 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| gbdt_odds_elo_swap | gbdt_ensemble | 1520 | -0.0066 [-0.0122, -0.0008] | -0.0021 [-0.0039, -0.0001] |
| gbdt_odds_elo_swap | odds_elo_lr | 1520 | +0.0227 [+0.0105, +0.0358] | +0.0061 [+0.0022, +0.0102] |
| gbdt_odds_elo_swap | odds_elo_lr_from_2020 | 1520 | +0.0134 [+0.0036, +0.0233] | +0.0036 [+0.0005, +0.0066] |
| gbdt_odds_elo_swap | b365_preclosing_proportional | 1520 | +0.0325 [+0.0219, +0.0438] | +0.0094 [+0.0061, +0.0129] |
| gbdt_odds_elo_plus | gbdt_ensemble | 1520 | -0.0066 [-0.0115, -0.0019] | -0.0022 [-0.0039, -0.0006] |
| gbdt_odds_elo_plus | odds_elo_lr | 1520 | +0.0227 [+0.0105, +0.0354] | +0.0059 [+0.0022, +0.0099] |
| gbdt_odds_elo_plus | odds_elo_lr_from_2020 | 1520 | +0.0134 [+0.0046, +0.0221] | +0.0034 [+0.0005, +0.0061] |
| gbdt_odds_elo_plus | b365_preclosing_proportional | 1520 | +0.0325 [+0.0224, +0.0432] | +0.0092 [+0.0062, +0.0124] |
| odds_elo_lr | odds_elo_lr_from_2020 | 1520 | -0.0093 [-0.0188, +0.0003] | -0.0025 [-0.0054, +0.0003] |
| odds_elo_lr | gbdt_ensemble | 1520 | -0.0293 [-0.0446, -0.0146] | -0.0081 [-0.0130, -0.0036] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- gbdt_odds_elo_swap: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- gbdt_odds_elo_plus: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
