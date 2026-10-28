# b2-13b-autoencoder-variants: Do dropout, batch norm or a different latent size make the b2-13 autoencoder code add to the odds-Elo score model? (development)

Generated 2026-10-28T09:22:34.800520+00:00 by `python -m experiments.b2_harness b2-13b-autoencoder-variants --stage development`. Registered 2026-10-28 in commit `7e6683f724`.

**Hypothesis.** User request after b2-13 (8-d autoencoder code: +0.0014 [-0.0052, +0.0085] vs the same score model without it): regularisation (dropout, batch norm) or a different code size might give a code that generalises better and adds to the odds-Elo score model. b2-13 also hinted at small-data trouble (worse in 2021/22, slightly better in the three later seasons).

**Decision rule.** Primary, per variant: pooled development log-loss difference variant minus odds_elo_poisson_from_2020. With six variants, an unadjusted 95% CI entirely below zero is treated as exploratory: it does not change production and triggers a separate pre-registered confirmatory test of that one variant against the full-history production model odds_elo_poisson_diag on data not used here. If no variant's CI lies entirely below zero, the autoencoder line is closed and production is unchanged. Secondary (descriptive): each variant minus odds_elo_poisson_ae (does the change improve the b2-13 network?), minus odds_elo_poisson_diag and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_ae2 | 1520 | 0.9599 | 0.1968 |
| odds_elo_poisson_ae4 | 1520 | 0.9620 | 0.1976 |
| odds_elo_poisson_ae16 | 1520 | 0.9648 | 0.1985 |
| odds_elo_poisson_ae8_dropout | 1520 | 0.9635 | 0.1979 |
| odds_elo_poisson_ae8_batchnorm | 1520 | 0.9636 | 0.1979 |
| odds_elo_poisson_ae8_dropout_batchnorm | 1520 | 0.9636 | 0.1980 |
| odds_elo_poisson_from_2020 | 1520 | 0.9615 | 0.1973 |
| odds_elo_poisson_ae | 1520 | 0.9629 | 0.1980 |
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_ae2 | odds_elo_poisson_from_2020 | 1520 | -0.0016 [-0.0046, +0.0017] | -0.0005 [-0.0015, +0.0004] |
| odds_elo_poisson_ae2 | odds_elo_poisson_ae | 1520 | -0.0030 [-0.0091, +0.0025] | -0.0012 [-0.0030, +0.0006] |
| odds_elo_poisson_ae2 | odds_elo_poisson_diag | 1520 | +0.0049 [-0.0033, +0.0133] | +0.0013 [-0.0012, +0.0039] |
| odds_elo_poisson_ae2 | b365_preclosing_proportional | 1520 | +0.0140 [+0.0062, +0.0218] | +0.0045 [+0.0022, +0.0068] |
| odds_elo_poisson_ae4 | odds_elo_poisson_from_2020 | 1520 | +0.0005 [-0.0033, +0.0051] | +0.0002 [-0.0010, +0.0017] |
| odds_elo_poisson_ae4 | odds_elo_poisson_ae | 1520 | -0.0009 [-0.0053, +0.0035] | -0.0004 [-0.0018, +0.0010] |
| odds_elo_poisson_ae4 | odds_elo_poisson_diag | 1520 | +0.0070 [-0.0016, +0.0162] | +0.0021 [-0.0007, +0.0051] |
| odds_elo_poisson_ae4 | b365_preclosing_proportional | 1520 | +0.0161 [+0.0079, +0.0244] | +0.0053 [+0.0027, +0.0079] |
| odds_elo_poisson_ae16 | odds_elo_poisson_from_2020 | 1520 | +0.0033 [-0.0036, +0.0111] | +0.0011 [-0.0011, +0.0035] |
| odds_elo_poisson_ae16 | odds_elo_poisson_ae | 1520 | +0.0019 [-0.0017, +0.0054] | +0.0005 [-0.0006, +0.0016] |
| odds_elo_poisson_ae16 | odds_elo_poisson_diag | 1520 | +0.0098 [+0.0005, +0.0203] | +0.0030 [+0.0001, +0.0064] |
| odds_elo_poisson_ae16 | b365_preclosing_proportional | 1520 | +0.0190 [+0.0102, +0.0280] | +0.0062 [+0.0036, +0.0090] |
| odds_elo_poisson_ae8_dropout | odds_elo_poisson_from_2020 | 1520 | +0.0021 [-0.0051, +0.0095] | +0.0006 [-0.0017, +0.0030] |
| odds_elo_poisson_ae8_dropout | odds_elo_poisson_ae | 1520 | +0.0007 [-0.0012, +0.0024] | -0.0000 [-0.0005, +0.0005] |
| odds_elo_poisson_ae8_dropout | odds_elo_poisson_diag | 1520 | +0.0086 [-0.0011, +0.0189] | +0.0025 [-0.0006, +0.0059] |
| odds_elo_poisson_ae8_dropout | b365_preclosing_proportional | 1520 | +0.0177 [+0.0092, +0.0267] | +0.0057 [+0.0031, +0.0085] |
| odds_elo_poisson_ae8_batchnorm | odds_elo_poisson_from_2020 | 1520 | +0.0021 [-0.0050, +0.0095] | +0.0006 [-0.0016, +0.0030] |
| odds_elo_poisson_ae8_batchnorm | odds_elo_poisson_ae | 1520 | +0.0007 [-0.0010, +0.0023] | -0.0000 [-0.0005, +0.0004] |
| odds_elo_poisson_ae8_batchnorm | odds_elo_poisson_diag | 1520 | +0.0086 [-0.0016, +0.0195] | +0.0024 [-0.0007, +0.0060] |
| odds_elo_poisson_ae8_batchnorm | b365_preclosing_proportional | 1520 | +0.0177 [+0.0090, +0.0271] | +0.0056 [+0.0029, +0.0086] |
| odds_elo_poisson_ae8_dropout_batchnorm | odds_elo_poisson_from_2020 | 1520 | +0.0022 [-0.0048, +0.0092] | +0.0007 [-0.0016, +0.0030] |
| odds_elo_poisson_ae8_dropout_batchnorm | odds_elo_poisson_ae | 1520 | +0.0008 [-0.0014, +0.0028] | +0.0000 [-0.0006, +0.0006] |
| odds_elo_poisson_ae8_dropout_batchnorm | odds_elo_poisson_diag | 1520 | +0.0087 [-0.0008, +0.0188] | +0.0025 [-0.0005, +0.0058] |
| odds_elo_poisson_ae8_dropout_batchnorm | b365_preclosing_proportional | 1520 | +0.0178 [+0.0092, +0.0269] | +0.0057 [+0.0031, +0.0086] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_ae2: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae4: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae16: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae8_dropout: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae8_batchnorm: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae8_dropout_batchnorm: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
