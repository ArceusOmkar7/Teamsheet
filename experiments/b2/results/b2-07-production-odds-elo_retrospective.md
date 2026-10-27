# b2-07-production-odds-elo: Should odds-derived Elo replace the result Elo in the production feature set? (retrospective)

Generated 2026-10-27T18:39:42.871551+00:00 by `python -m experiments.b2_harness b2-07-production-odds-elo --stage retrospective`. Registered 2026-10-28 in commit `b36d46532f`.

**Hypothesis.** b2-03 found the odds-derived Elo 0.0066 better than a goal-margin Elo as a single covariate, and b2-06 found a logit on odds Elo alone 0.029 better than the production GBDT ensemble on its 61 features (2021/22-2024/25). Swapping the production goal-margin Elo for the odds Elo inside the production recipe should therefore lower its log loss.

**Decision rule.** Primary: pooled development log-loss difference gbdt_odds_elo_swap minus gbdt_ensemble. If its paired 95% CI lies entirely below zero, the odds Elo replaces the goal-margin Elo in the production feature set (the production retrain, live odds-Elo pipeline and benchmark update are a separate step agreed with the user). If the CI includes zero, the production features are unchanged. Secondary (descriptive, they do not change production by themselves): gbdt_odds_elo_plus minus gbdt_ensemble; each candidate minus odds_elo_lr and minus odds_elo_lr_from_2020 (does the 61-feature set add anything to the odds Elo?); odds_elo_lr minus odds_elo_lr_from_2020 (value of the longer history). If odds_elo_lr beats every ensemble variant with a CI entirely below zero, that is recorded as evidence for a separate pre-registered comparison of the odds-Elo logit as the production match model. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| gbdt_odds_elo_swap | 380 | 1.0389 | 0.2116 |
| gbdt_odds_elo_plus | 380 | 1.0377 | 0.2111 |
| gbdt_ensemble | 380 | 1.0417 | 0.2125 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| odds_elo_lr_from_2020 | 380 | 1.0256 | 0.2089 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| gbdt_odds_elo_swap | gbdt_ensemble | 380 | -0.0029 [-0.0122, +0.0070] | -0.0009 [-0.0041, +0.0025] |
| gbdt_odds_elo_swap | odds_elo_lr | 380 | +0.0148 [-0.0032, +0.0322] | +0.0030 [-0.0016, +0.0077] |
| gbdt_odds_elo_swap | odds_elo_lr_from_2020 | 380 | +0.0133 [-0.0001, +0.0263] | +0.0027 [-0.0011, +0.0068] |
| gbdt_odds_elo_swap | b365_preclosing_proportional | 380 | +0.0203 [+0.0065, +0.0342] | +0.0059 [+0.0017, +0.0100] |
| gbdt_odds_elo_plus | gbdt_ensemble | 380 | -0.0040 [-0.0114, +0.0041] | -0.0014 [-0.0038, +0.0013] |
| gbdt_odds_elo_plus | odds_elo_lr | 380 | +0.0136 [-0.0046, +0.0306] | +0.0026 [-0.0022, +0.0071] |
| gbdt_odds_elo_plus | odds_elo_lr_from_2020 | 380 | +0.0121 [-0.0012, +0.0252] | +0.0023 [-0.0015, +0.0063] |
| gbdt_odds_elo_plus | b365_preclosing_proportional | 380 | +0.0191 [+0.0055, +0.0320] | +0.0054 [+0.0015, +0.0093] |
| odds_elo_lr | odds_elo_lr_from_2020 | 380 | -0.0015 [-0.0103, +0.0076] | -0.0003 [-0.0027, +0.0020] |
| odds_elo_lr | gbdt_ensemble | 380 | -0.0177 [-0.0381, +0.0050] | -0.0039 [-0.0102, +0.0024] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
