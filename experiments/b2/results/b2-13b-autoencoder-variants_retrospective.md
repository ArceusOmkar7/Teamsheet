# b2-13b-autoencoder-variants: Do dropout, batch norm or a different latent size make the b2-13 autoencoder code add to the odds-Elo score model? (retrospective)

Generated 2026-10-28T09:25:25.732090+00:00 by `python -m experiments.b2_harness b2-13b-autoencoder-variants --stage retrospective`. Registered 2026-10-28 in commit `7e6683f724`.

**Hypothesis.** User request after b2-13 (8-d autoencoder code: +0.0014 [-0.0052, +0.0085] vs the same score model without it): regularisation (dropout, batch norm) or a different code size might give a code that generalises better and adds to the odds-Elo score model. b2-13 also hinted at small-data trouble (worse in 2021/22, slightly better in the three later seasons).

**Decision rule.** Primary, per variant: pooled development log-loss difference variant minus odds_elo_poisson_from_2020. With six variants, an unadjusted 95% CI entirely below zero is treated as exploratory: it does not change production and triggers a separate pre-registered confirmatory test of that one variant against the full-history production model odds_elo_poisson_diag on data not used here. If no variant's CI lies entirely below zero, the autoencoder line is closed and production is unchanged. Secondary (descriptive): each variant minus odds_elo_poisson_ae (does the change improve the b2-13 network?), minus odds_elo_poisson_diag and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_ae2 | 380 | 1.0241 | 0.2080 |
| odds_elo_poisson_ae4 | 380 | 1.0230 | 0.2075 |
| odds_elo_poisson_ae16 | 380 | 1.0274 | 0.2092 |
| odds_elo_poisson_ae8_dropout | 380 | 1.0247 | 0.2081 |
| odds_elo_poisson_ae8_batchnorm | 380 | 1.0262 | 0.2086 |
| odds_elo_poisson_ae8_dropout_batchnorm | 380 | 1.0252 | 0.2083 |
| odds_elo_poisson_from_2020 | 380 | 1.0260 | 0.2086 |
| odds_elo_poisson_ae | 380 | 1.0271 | 0.2089 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_ae2 | odds_elo_poisson_from_2020 | 380 | -0.0019 [-0.0066, +0.0033] | -0.0006 [-0.0023, +0.0013] |
| odds_elo_poisson_ae2 | odds_elo_poisson_ae | 380 | -0.0030 [-0.0086, +0.0025] | -0.0009 [-0.0027, +0.0008] |
| odds_elo_poisson_ae2 | odds_elo_poisson_diag | 380 | +0.0024 [-0.0076, +0.0124] | +0.0002 [-0.0026, +0.0033] |
| odds_elo_poisson_ae2 | b365_preclosing_proportional | 380 | +0.0056 [-0.0071, +0.0191] | +0.0023 [-0.0017, +0.0064] |
| odds_elo_poisson_ae4 | odds_elo_poisson_from_2020 | 380 | -0.0030 [-0.0089, +0.0034] | -0.0011 [-0.0030, +0.0010] |
| odds_elo_poisson_ae4 | odds_elo_poisson_ae | 380 | -0.0041 [-0.0098, +0.0010] | -0.0014 [-0.0033, +0.0003] |
| odds_elo_poisson_ae4 | odds_elo_poisson_diag | 380 | +0.0013 [-0.0100, +0.0122] | -0.0003 [-0.0033, +0.0029] |
| odds_elo_poisson_ae4 | b365_preclosing_proportional | 380 | +0.0044 [-0.0086, +0.0181] | +0.0018 [-0.0022, +0.0059] |
| odds_elo_poisson_ae16 | odds_elo_poisson_from_2020 | 380 | +0.0014 [-0.0098, +0.0128] | +0.0006 [-0.0030, +0.0041] |
| odds_elo_poisson_ae16 | odds_elo_poisson_ae | 380 | +0.0003 [-0.0060, +0.0069] | +0.0003 [-0.0018, +0.0023] |
| odds_elo_poisson_ae16 | odds_elo_poisson_diag | 380 | +0.0057 [-0.0101, +0.0199] | +0.0015 [-0.0031, +0.0060] |
| odds_elo_poisson_ae16 | b365_preclosing_proportional | 380 | +0.0089 [-0.0062, +0.0238] | +0.0035 [-0.0012, +0.0081] |
| odds_elo_poisson_ae8_dropout | odds_elo_poisson_from_2020 | 380 | -0.0013 [-0.0125, +0.0099] | -0.0005 [-0.0042, +0.0031] |
| odds_elo_poisson_ae8_dropout | odds_elo_poisson_ae | 380 | -0.0024 [-0.0059, +0.0008] | -0.0009 [-0.0020, +0.0003] |
| odds_elo_poisson_ae8_dropout | odds_elo_poisson_diag | 380 | +0.0030 [-0.0117, +0.0172] | +0.0003 [-0.0039, +0.0047] |
| odds_elo_poisson_ae8_dropout | b365_preclosing_proportional | 380 | +0.0061 [-0.0093, +0.0223] | +0.0023 [-0.0026, +0.0074] |
| odds_elo_poisson_ae8_batchnorm | odds_elo_poisson_from_2020 | 380 | +0.0002 [-0.0085, +0.0089] | +0.0000 [-0.0028, +0.0029] |
| odds_elo_poisson_ae8_batchnorm | odds_elo_poisson_ae | 380 | -0.0009 [-0.0037, +0.0020] | -0.0003 [-0.0013, +0.0007] |
| odds_elo_poisson_ae8_batchnorm | odds_elo_poisson_diag | 380 | +0.0045 [-0.0084, +0.0170] | +0.0009 [-0.0027, +0.0046] |
| odds_elo_poisson_ae8_batchnorm | b365_preclosing_proportional | 380 | +0.0077 [-0.0060, +0.0225] | +0.0029 [-0.0014, +0.0075] |
| odds_elo_poisson_ae8_dropout_batchnorm | odds_elo_poisson_from_2020 | 380 | -0.0008 [-0.0114, +0.0097] | -0.0003 [-0.0038, +0.0034] |
| odds_elo_poisson_ae8_dropout_batchnorm | odds_elo_poisson_ae | 380 | -0.0019 [-0.0053, +0.0013] | -0.0006 [-0.0018, +0.0006] |
| odds_elo_poisson_ae8_dropout_batchnorm | odds_elo_poisson_diag | 380 | +0.0035 [-0.0109, +0.0174] | +0.0006 [-0.0036, +0.0049] |
| odds_elo_poisson_ae8_dropout_batchnorm | b365_preclosing_proportional | 380 | +0.0067 [-0.0084, +0.0224] | +0.0026 [-0.0022, +0.0075] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
