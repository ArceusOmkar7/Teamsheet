# b2-13-autoencoder: Does an autoencoder compression of the 61 features plus odds Elo add to the odds-Elo score model? (retrospective)

Generated 2026-10-28T08:41:53.362471+00:00 by `python -m experiments.b2_harness b2-13-autoencoder --stage retrospective`. Registered 2026-10-28 in commit `8971c6bbcc`.

**Hypothesis.** User request: try an autoencoder for dimensionality reduction on the production 61 pre-lineup features, with the odds Elo included. The 61 features overfit as raw GBDT inputs (b2-06/b2-07: every learner on them trails the one-covariate odds Elo); a low-dimensional, unsupervised summary might keep whatever signal they hold without the overfitting, and so add to the odds-Elo score model.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_ae minus odds_elo_poisson_from_2020. Only if its paired 95% CI lies entirely below zero is the autoencoder pursued, through a separate pre-registered test against the full-history production model odds_elo_poisson_diag; otherwise production is unchanged and the 61-feature set stays retired. Secondary (descriptive): odds_elo_poisson_ae minus odds_elo_poisson_pca (does the non-linear compression beat the linear one?); ae_lr minus odds_elo_lr_from_2020 and minus gbdt_ensemble (is the 8-d summary better than the raw 61 features, and does it beat the odds Elo alone?); every candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_ae | 380 | 1.0271 | 0.2089 |
| ae_lr | 380 | 1.0403 | 0.2118 |
| odds_elo_poisson_pca | 380 | 1.0251 | 0.2082 |
| odds_elo_poisson_from_2020 | 380 | 1.0260 | 0.2086 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| pca_lr | 380 | 1.0342 | 0.2105 |
| odds_elo_lr_from_2020 | 380 | 1.0256 | 0.2089 |
| gbdt_ensemble | 380 | 1.0417 | 0.2125 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_ae | odds_elo_poisson_from_2020 | 380 | +0.0011 [-0.0079, +0.0106] | +0.0003 [-0.0025, +0.0034] |
| odds_elo_poisson_ae | odds_elo_poisson_diag | 380 | +0.0054 [-0.0079, +0.0184] | +0.0012 [-0.0025, +0.0050] |
| odds_elo_poisson_ae | pca_lr | 380 | -0.0071 [-0.0237, +0.0110] | -0.0015 [-0.0070, +0.0044] |
| odds_elo_poisson_ae | odds_elo_lr_from_2020 | 380 | +0.0016 [-0.0086, +0.0117] | +0.0001 [-0.0032, +0.0034] |
| odds_elo_poisson_ae | gbdt_ensemble | 380 | -0.0146 [-0.0279, -0.0003] | -0.0036 [-0.0082, +0.0010] |
| odds_elo_poisson_ae | b365_preclosing_proportional | 380 | +0.0086 [-0.0061, +0.0244] | +0.0032 [-0.0015, +0.0083] |
| ae_lr | odds_elo_poisson_from_2020 | 380 | +0.0143 [-0.0132, +0.0445] | +0.0032 [-0.0049, +0.0114] |
| ae_lr | odds_elo_poisson_diag | 380 | +0.0186 [-0.0119, +0.0506] | +0.0041 [-0.0044, +0.0129] |
| ae_lr | pca_lr | 380 | +0.0062 [-0.0049, +0.0195] | +0.0014 [-0.0014, +0.0042] |
| ae_lr | odds_elo_lr_from_2020 | 380 | +0.0148 [-0.0138, +0.0456] | +0.0030 [-0.0055, +0.0113] |
| ae_lr | gbdt_ensemble | 380 | -0.0014 [-0.0216, +0.0219] | -0.0007 [-0.0062, +0.0052] |
| ae_lr | b365_preclosing_proportional | 380 | +0.0218 [-0.0093, +0.0558] | +0.0061 [-0.0030, +0.0154] |
| odds_elo_poisson_pca | odds_elo_poisson_from_2020 | 380 | -0.0009 [-0.0105, +0.0085] | -0.0004 [-0.0035, +0.0028] |
| odds_elo_poisson_pca | odds_elo_poisson_diag | 380 | +0.0034 [-0.0102, +0.0160] | +0.0004 [-0.0035, +0.0044] |
| odds_elo_poisson_pca | pca_lr | 380 | -0.0091 [-0.0257, +0.0085] | -0.0023 [-0.0076, +0.0034] |
| odds_elo_poisson_pca | odds_elo_lr_from_2020 | 380 | -0.0005 [-0.0114, +0.0097] | -0.0007 [-0.0042, +0.0027] |
| odds_elo_poisson_pca | gbdt_ensemble | 380 | -0.0166 [-0.0297, -0.0036] | -0.0043 [-0.0089, +0.0002] |
| odds_elo_poisson_pca | b365_preclosing_proportional | 380 | +0.0065 [-0.0082, +0.0211] | +0.0024 [-0.0020, +0.0072] |
| odds_elo_poisson_ae | odds_elo_poisson_pca | 380 | +0.0020 [-0.0015, +0.0058] | +0.0007 [-0.0005, +0.0020] |
| ae_lr | pca_lr | 380 | +0.0062 [-0.0049, +0.0195] | +0.0014 [-0.0014, +0.0042] |
| odds_elo_poisson_from_2020 | odds_elo_poisson_diag | 380 | +0.0043 [-0.0034, +0.0122] | +0.0008 [-0.0012, +0.0030] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
