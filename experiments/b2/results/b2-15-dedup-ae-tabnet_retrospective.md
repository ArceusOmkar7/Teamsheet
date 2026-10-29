# b2-15-dedup-ae-tabnet: With the redundant features removed, does TabNet on the remaining 47 plus odds Elo, or on an autoencoder code of them, add to the odds-Elo score model? (retrospective)

Generated 2026-10-29T05:45:10.961976+00:00 by `python -m experiments.b2_harness b2-15-dedup-ae-tabnet --stage retrospective`. Registered 2026-10-29 in commit `f49a440748`.

**Hypothesis.** User request after b2-14: remove redundant features from the 61, then combine the b2-13 autoencoder with TabNet. A check on data/processed/match_features.csv (2,360 rows) found the 61 columns have rank 54: eight columns are exact home-minus-away or xG-form differences of other columns (elo_diff to within the 0.01 rounding; points, rest days, xG form, two attack-vs-defence edges, creativity clash, starter availability), three are ratios and one a product of other columns (attack-vs-defence ratios, attack_dominance_ratio, elo_x_rest_diff), and both squad rotation scores equal 1 minus starter availability except in rows where both are fill defaults (sums 1.0 in 2,337 and 2,345 rows, 1.1 otherwise). These 14 carry no information the other 47 lack, but they weight the autoencoder's reconstruction loss toward a few signals (the goal-margin Elo appears three times) and give TabNet duplicated inputs. Without them the code might summarise the rest better, and TabNet might use the odds Elo better.

**Decision rule.** Primary, per candidate: pooled development log-loss difference candidate minus odds_elo_poisson_from_2020 (the score model on odds Elo alone, trained on the same 2020/21+ seasons). With seven candidates, an unadjusted 95% CI entirely below zero is exploratory: it does not change production and triggers a separate pre-registered confirmatory test of that one candidate against the full-history production model odds_elo_poisson_diag on data not used here. If no candidate's CI lies entirely below zero, production is unchanged and the autoencoder-plus-TabNet line is closed. Secondary (descriptive): tabnet_dedup_odds_elo_5seeds minus tabnet_odds_elo_5seeds (does removing redundant features help TabNet?); each tabnet code variant minus tabnet_dedup_odds_elo_5seeds (does compression help TabNet?); tabnet_ae8_dedup_5seeds minus tabnet_pca8_dedup_5seeds (non-linear vs linear code); odds_elo_poisson_ae8_dedup minus odds_elo_poisson_ae and odds_elo_poisson_ae2_dedup minus odds_elo_poisson_ae2 (does removing redundant features help the autoencoder code?); every candidate minus odds_elo_poisson_diag and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabnet_dedup_odds_elo_5seeds | 380 | 1.0322 | 0.2093 |
| tabnet_ae2_dedup_5seeds | 380 | 1.0210 | 0.2072 |
| tabnet_ae4_dedup_5seeds | 380 | 1.0284 | 0.2096 |
| tabnet_ae8_dedup_5seeds | 380 | 1.0264 | 0.2085 |
| tabnet_pca8_dedup_5seeds | 380 | 1.0260 | 0.2084 |
| odds_elo_poisson_ae2_dedup | 380 | 1.0244 | 0.2081 |
| odds_elo_poisson_ae8_dedup | 380 | 1.0254 | 0.2084 |
| odds_elo_poisson_from_2020 | 380 | 1.0260 | 0.2086 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| tabnet_odds_elo_5seeds | 380 | 1.0285 | 0.2090 |
| odds_elo_poisson_ae | 380 | 1.0271 | 0.2089 |
| odds_elo_poisson_ae2 | 380 | 1.0241 | 0.2080 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_from_2020 | 380 | +0.0062 [-0.0112, +0.0211] | +0.0007 [-0.0046, +0.0053] |
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_diag | 380 | +0.0105 [-0.0089, +0.0267] | +0.0015 [-0.0035, +0.0058] |
| tabnet_dedup_odds_elo_5seeds | tabnet_odds_elo_5seeds | 380 | +0.0037 [-0.0142, +0.0208] | +0.0003 [-0.0051, +0.0053] |
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_ae | 380 | +0.0051 [-0.0092, +0.0183] | +0.0003 [-0.0041, +0.0045] |
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_ae2 | 380 | +0.0080 [-0.0073, +0.0213] | +0.0013 [-0.0035, +0.0055] |
| tabnet_dedup_odds_elo_5seeds | b365_preclosing_proportional | 380 | +0.0136 [-0.0073, +0.0322] | +0.0035 [-0.0025, +0.0090] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_from_2020 | 380 | -0.0050 [-0.0128, +0.0025] | -0.0014 [-0.0032, +0.0003] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_diag | 380 | -0.0007 [-0.0091, +0.0070] | -0.0006 [-0.0029, +0.0018] |
| tabnet_ae2_dedup_5seeds | tabnet_odds_elo_5seeds | 380 | -0.0075 [-0.0204, +0.0052] | -0.0018 [-0.0049, +0.0012] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_ae | 380 | -0.0061 [-0.0162, +0.0038] | -0.0018 [-0.0044, +0.0006] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_ae2 | 380 | -0.0032 [-0.0113, +0.0051] | -0.0008 [-0.0027, +0.0009] |
| tabnet_ae2_dedup_5seeds | b365_preclosing_proportional | 380 | +0.0024 [-0.0109, +0.0163] | +0.0014 [-0.0022, +0.0051] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_from_2020 | 380 | +0.0024 [-0.0044, +0.0099] | +0.0010 [-0.0007, +0.0031] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_diag | 380 | +0.0067 [-0.0035, +0.0174] | +0.0018 [-0.0012, +0.0052] |
| tabnet_ae4_dedup_5seeds | tabnet_odds_elo_5seeds | 380 | -0.0001 [-0.0112, +0.0113] | +0.0006 [-0.0024, +0.0039] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_ae | 380 | +0.0013 [-0.0085, +0.0109] | +0.0007 [-0.0019, +0.0033] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_ae2 | 380 | +0.0043 [-0.0037, +0.0122] | +0.0016 [-0.0004, +0.0036] |
| tabnet_ae4_dedup_5seeds | b365_preclosing_proportional | 380 | +0.0099 [-0.0024, +0.0232] | +0.0038 [-0.0002, +0.0081] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_from_2020 | 380 | +0.0004 [-0.0075, +0.0075] | -0.0001 [-0.0023, +0.0019] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_diag | 380 | +0.0047 [-0.0046, +0.0135] | +0.0007 [-0.0016, +0.0028] |
| tabnet_ae8_dedup_5seeds | tabnet_odds_elo_5seeds | 380 | -0.0022 [-0.0133, +0.0100] | -0.0005 [-0.0041, +0.0033] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_ae | 380 | -0.0007 [-0.0096, +0.0089] | -0.0005 [-0.0033, +0.0026] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_ae2 | 380 | +0.0022 [-0.0055, +0.0099] | +0.0005 [-0.0019, +0.0028] |
| tabnet_ae8_dedup_5seeds | b365_preclosing_proportional | 380 | +0.0078 [-0.0046, +0.0199] | +0.0027 [-0.0012, +0.0066] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_from_2020 | 380 | -0.0001 [-0.0124, +0.0111] | -0.0002 [-0.0035, +0.0030] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_diag | 380 | +0.0042 [-0.0111, +0.0177] | +0.0007 [-0.0031, +0.0041] |
| tabnet_pca8_dedup_5seeds | tabnet_odds_elo_5seeds | 380 | -0.0026 [-0.0133, +0.0070] | -0.0005 [-0.0037, +0.0023] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_ae | 380 | -0.0011 [-0.0111, +0.0078] | -0.0005 [-0.0032, +0.0020] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_ae2 | 380 | +0.0018 [-0.0094, +0.0119] | +0.0004 [-0.0026, +0.0031] |
| tabnet_pca8_dedup_5seeds | b365_preclosing_proportional | 380 | +0.0074 [-0.0060, +0.0210] | +0.0027 [-0.0013, +0.0068] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_from_2020 | 380 | -0.0017 [-0.0061, +0.0027] | -0.0005 [-0.0021, +0.0011] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_diag | 380 | +0.0026 [-0.0066, +0.0112] | +0.0003 [-0.0023, +0.0029] |
| odds_elo_poisson_ae2_dedup | tabnet_odds_elo_5seeds | 380 | -0.0042 [-0.0146, +0.0063] | -0.0009 [-0.0040, +0.0021] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_ae | 380 | -0.0028 [-0.0102, +0.0043] | -0.0009 [-0.0032, +0.0014] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_ae2 | 380 | +0.0002 [-0.0032, +0.0039] | +0.0001 [-0.0011, +0.0013] |
| odds_elo_poisson_ae2_dedup | b365_preclosing_proportional | 380 | +0.0058 [-0.0060, +0.0185] | +0.0023 [-0.0013, +0.0061] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_from_2020 | 380 | -0.0006 [-0.0096, +0.0091] | -0.0002 [-0.0030, +0.0029] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_diag | 380 | +0.0036 [-0.0095, +0.0166] | +0.0007 [-0.0031, +0.0045] |
| odds_elo_poisson_ae8_dedup | tabnet_odds_elo_5seeds | 380 | -0.0032 [-0.0128, +0.0072] | -0.0006 [-0.0033, +0.0023] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_ae | 380 | -0.0017 [-0.0057, +0.0025] | -0.0005 [-0.0018, +0.0008] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_ae2 | 380 | +0.0012 [-0.0050, +0.0079] | +0.0004 [-0.0014, +0.0025] |
| odds_elo_poisson_ae8_dedup | b365_preclosing_proportional | 380 | +0.0068 [-0.0086, +0.0233] | +0.0027 [-0.0020, +0.0077] |
| tabnet_ae2_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 380 | -0.0112 [-0.0265, +0.0053] | -0.0021 [-0.0062, +0.0025] |
| tabnet_ae4_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 380 | -0.0038 [-0.0210, +0.0149] | +0.0003 [-0.0050, +0.0063] |
| tabnet_ae8_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 380 | -0.0058 [-0.0221, +0.0114] | -0.0008 [-0.0058, +0.0044] |
| tabnet_pca8_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 380 | -0.0062 [-0.0207, +0.0083] | -0.0008 [-0.0052, +0.0036] |
| tabnet_ae8_dedup_5seeds | tabnet_pca8_dedup_5seeds | 380 | +0.0004 [-0.0101, +0.0129] | +0.0000 [-0.0030, +0.0036] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
