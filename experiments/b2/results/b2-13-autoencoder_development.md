# b2-13-autoencoder: Does an autoencoder compression of the 61 features plus odds Elo add to the odds-Elo score model? (development)

Generated 2026-10-28T08:40:31.972081+00:00 by `python -m experiments.b2_harness b2-13-autoencoder --stage development`. Registered 2026-10-28 in commit `8971c6bbcc`.

**Hypothesis.** User request: try an autoencoder for dimensionality reduction on the production 61 pre-lineup features, with the odds Elo included. The 61 features overfit as raw GBDT inputs (b2-06/b2-07: every learner on them trails the one-covariate odds Elo); a low-dimensional, unsupervised summary might keep whatever signal they hold without the overfitting, and so add to the odds-Elo score model.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_ae minus odds_elo_poisson_from_2020. Only if its paired 95% CI lies entirely below zero is the autoencoder pursued, through a separate pre-registered test against the full-history production model odds_elo_poisson_diag; otherwise production is unchanged and the 61-feature set stays retired. Secondary (descriptive): odds_elo_poisson_ae minus odds_elo_poisson_pca (does the non-linear compression beat the linear one?); ae_lr minus odds_elo_lr_from_2020 and minus gbdt_ensemble (is the 8-d summary better than the raw 61 features, and does it beat the odds Elo alone?); every candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_ae | 1520 | 0.9629 | 0.1980 |
| ae_lr | 1520 | 0.9908 | 0.2060 |
| odds_elo_poisson_pca | 1520 | 0.9625 | 0.1977 |
| odds_elo_poisson_from_2020 | 1520 | 0.9615 | 0.1973 |
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| pca_lr | 1520 | 0.9894 | 0.2052 |
| odds_elo_lr_from_2020 | 1520 | 0.9650 | 0.1981 |
| gbdt_ensemble | 1520 | 0.9850 | 0.2038 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_ae | odds_elo_poisson_from_2020 | 1520 | +0.0014 [-0.0052, +0.0085] | +0.0006 [-0.0015, +0.0029] |
| odds_elo_poisson_ae | odds_elo_poisson_diag | 1520 | +0.0079 [-0.0020, +0.0181] | +0.0025 [-0.0006, +0.0058] |
| odds_elo_poisson_ae | pca_lr | 1520 | -0.0266 [-0.0374, -0.0166] | -0.0073 [-0.0107, -0.0040] |
| odds_elo_poisson_ae | odds_elo_lr_from_2020 | 1520 | -0.0021 [-0.0092, +0.0053] | -0.0002 [-0.0023, +0.0021] |
| odds_elo_poisson_ae | gbdt_ensemble | 1520 | -0.0221 [-0.0336, -0.0103] | -0.0058 [-0.0094, -0.0022] |
| odds_elo_poisson_ae | b365_preclosing_proportional | 1520 | +0.0170 [+0.0085, +0.0258] | +0.0057 [+0.0031, +0.0084] |
| ae_lr | odds_elo_poisson_from_2020 | 1520 | +0.0294 [+0.0159, +0.0439] | +0.0087 [+0.0041, +0.0134] |
| ae_lr | odds_elo_poisson_diag | 1520 | +0.0359 [+0.0208, +0.0524] | +0.0105 [+0.0056, +0.0158] |
| ae_lr | pca_lr | 1520 | +0.0014 [-0.0037, +0.0065] | +0.0008 [-0.0007, +0.0022] |
| ae_lr | odds_elo_lr_from_2020 | 1520 | +0.0259 [+0.0124, +0.0401] | +0.0079 [+0.0034, +0.0126] |
| ae_lr | gbdt_ensemble | 1520 | +0.0059 [-0.0034, +0.0164] | +0.0023 [-0.0007, +0.0055] |
| ae_lr | b365_preclosing_proportional | 1520 | +0.0450 [+0.0319, +0.0597] | +0.0137 [+0.0097, +0.0182] |
| odds_elo_poisson_pca | odds_elo_poisson_from_2020 | 1520 | +0.0011 [-0.0049, +0.0070] | +0.0004 [-0.0015, +0.0023] |
| odds_elo_poisson_pca | odds_elo_poisson_diag | 1520 | +0.0076 [-0.0014, +0.0166] | +0.0022 [-0.0005, +0.0053] |
| odds_elo_poisson_pca | pca_lr | 1520 | -0.0269 [-0.0375, -0.0172] | -0.0075 [-0.0108, -0.0043] |
| odds_elo_poisson_pca | odds_elo_lr_from_2020 | 1520 | -0.0024 [-0.0091, +0.0041] | -0.0004 [-0.0024, +0.0016] |
| odds_elo_poisson_pca | gbdt_ensemble | 1520 | -0.0225 [-0.0338, -0.0112] | -0.0060 [-0.0096, -0.0026] |
| odds_elo_poisson_pca | b365_preclosing_proportional | 1520 | +0.0167 [+0.0084, +0.0250] | +0.0054 [+0.0031, +0.0080] |
| odds_elo_poisson_ae | odds_elo_poisson_pca | 1520 | +0.0004 [-0.0021, +0.0031] | +0.0002 [-0.0005, +0.0010] |
| ae_lr | pca_lr | 1520 | +0.0014 [-0.0037, +0.0065] | +0.0008 [-0.0007, +0.0022] |
| odds_elo_poisson_from_2020 | odds_elo_poisson_diag | 1520 | +0.0065 [-0.0014, +0.0143] | +0.0019 [-0.0005, +0.0042] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_ae: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- ae_lr: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_pca: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
