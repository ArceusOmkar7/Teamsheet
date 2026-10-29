# b2-15-dedup-ae-tabnet: With the redundant features removed, does TabNet on the remaining 47 plus odds Elo, or on an autoencoder code of them, add to the odds-Elo score model? (development)

Generated 2026-10-29T05:36:13.686592+00:00 by `python -m experiments.b2_harness b2-15-dedup-ae-tabnet --stage development`. Registered 2026-10-29 in commit `f49a440748`.

**Hypothesis.** User request after b2-14: remove redundant features from the 61, then combine the b2-13 autoencoder with TabNet. A check on data/processed/match_features.csv (2,360 rows) found the 61 columns have rank 54: eight columns are exact home-minus-away or xG-form differences of other columns (elo_diff to within the 0.01 rounding; points, rest days, xG form, two attack-vs-defence edges, creativity clash, starter availability), three are ratios and one a product of other columns (attack-vs-defence ratios, attack_dominance_ratio, elo_x_rest_diff), and both squad rotation scores equal 1 minus starter availability except in rows where both are fill defaults (sums 1.0 in 2,337 and 2,345 rows, 1.1 otherwise). These 14 carry no information the other 47 lack, but they weight the autoencoder's reconstruction loss toward a few signals (the goal-margin Elo appears three times) and give TabNet duplicated inputs. Without them the code might summarise the rest better, and TabNet might use the odds Elo better.

**Decision rule.** Primary, per candidate: pooled development log-loss difference candidate minus odds_elo_poisson_from_2020 (the score model on odds Elo alone, trained on the same 2020/21+ seasons). With seven candidates, an unadjusted 95% CI entirely below zero is exploratory: it does not change production and triggers a separate pre-registered confirmatory test of that one candidate against the full-history production model odds_elo_poisson_diag on data not used here. If no candidate's CI lies entirely below zero, production is unchanged and the autoencoder-plus-TabNet line is closed. Secondary (descriptive): tabnet_dedup_odds_elo_5seeds minus tabnet_odds_elo_5seeds (does removing redundant features help TabNet?); each tabnet code variant minus tabnet_dedup_odds_elo_5seeds (does compression help TabNet?); tabnet_ae8_dedup_5seeds minus tabnet_pca8_dedup_5seeds (non-linear vs linear code); odds_elo_poisson_ae8_dedup minus odds_elo_poisson_ae and odds_elo_poisson_ae2_dedup minus odds_elo_poisson_ae2 (does removing redundant features help the autoencoder code?); every candidate minus odds_elo_poisson_diag and minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabnet_dedup_odds_elo_5seeds | 1520 | 0.9974 | 0.2096 |
| tabnet_ae2_dedup_5seeds | 1520 | 0.9747 | 0.2001 |
| tabnet_ae4_dedup_5seeds | 1520 | 0.9769 | 0.2012 |
| tabnet_ae8_dedup_5seeds | 1520 | 0.9744 | 0.2003 |
| tabnet_pca8_dedup_5seeds | 1520 | 0.9813 | 0.2020 |
| odds_elo_poisson_ae2_dedup | 1520 | 0.9602 | 0.1971 |
| odds_elo_poisson_ae8_dedup | 1520 | 0.9631 | 0.1979 |
| odds_elo_poisson_from_2020 | 1520 | 0.9615 | 0.1973 |
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| tabnet_odds_elo_5seeds | 1520 | 0.9896 | 0.2055 |
| odds_elo_poisson_ae | 1520 | 0.9629 | 0.1980 |
| odds_elo_poisson_ae2 | 1520 | 0.9599 | 0.1968 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_from_2020 | 1520 | +0.0359 [+0.0250, +0.0475] | +0.0123 [+0.0085, +0.0163] |
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_diag | 1520 | +0.0424 [+0.0290, +0.0574] | +0.0142 [+0.0097, +0.0189] |
| tabnet_dedup_odds_elo_5seeds | tabnet_odds_elo_5seeds | 1520 | +0.0078 [-0.0006, +0.0161] | +0.0041 [+0.0014, +0.0069] |
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_ae | 1520 | +0.0345 [+0.0227, +0.0466] | +0.0117 [+0.0080, +0.0157] |
| tabnet_dedup_odds_elo_5seeds | odds_elo_poisson_ae2 | 1520 | +0.0375 [+0.0262, +0.0494] | +0.0128 [+0.0092, +0.0167] |
| tabnet_dedup_odds_elo_5seeds | b365_preclosing_proportional | 1520 | +0.0515 [+0.0383, +0.0663] | +0.0174 [+0.0132, +0.0218] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_from_2020 | 1520 | +0.0133 [+0.0073, +0.0196] | +0.0027 [+0.0012, +0.0045] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_diag | 1520 | +0.0198 [+0.0109, +0.0290] | +0.0046 [+0.0020, +0.0075] |
| tabnet_ae2_dedup_5seeds | tabnet_odds_elo_5seeds | 1520 | -0.0149 [-0.0238, -0.0050] | -0.0055 [-0.0082, -0.0026] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_ae | 1520 | +0.0119 [+0.0051, +0.0191] | +0.0021 [+0.0005, +0.0039] |
| tabnet_ae2_dedup_5seeds | odds_elo_poisson_ae2 | 1520 | +0.0149 [+0.0087, +0.0213] | +0.0033 [+0.0018, +0.0049] |
| tabnet_ae2_dedup_5seeds | b365_preclosing_proportional | 1520 | +0.0289 [+0.0199, +0.0379] | +0.0078 [+0.0052, +0.0105] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_from_2020 | 1520 | +0.0154 [+0.0084, +0.0224] | +0.0038 [+0.0017, +0.0060] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_diag | 1520 | +0.0219 [+0.0133, +0.0308] | +0.0057 [+0.0029, +0.0087] |
| tabnet_ae4_dedup_5seeds | tabnet_odds_elo_5seeds | 1520 | -0.0127 [-0.0214, -0.0033] | -0.0044 [-0.0069, -0.0017] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_ae | 1520 | +0.0140 [+0.0068, +0.0213] | +0.0032 [+0.0012, +0.0053] |
| tabnet_ae4_dedup_5seeds | odds_elo_poisson_ae2 | 1520 | +0.0170 [+0.0098, +0.0241] | +0.0044 [+0.0023, +0.0065] |
| tabnet_ae4_dedup_5seeds | b365_preclosing_proportional | 1520 | +0.0310 [+0.0218, +0.0404] | +0.0089 [+0.0062, +0.0117] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_from_2020 | 1520 | +0.0129 [+0.0061, +0.0202] | +0.0030 [+0.0012, +0.0049] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_diag | 1520 | +0.0194 [+0.0094, +0.0294] | +0.0048 [+0.0019, +0.0080] |
| tabnet_ae8_dedup_5seeds | tabnet_odds_elo_5seeds | 1520 | -0.0152 [-0.0250, -0.0048] | -0.0052 [-0.0080, -0.0023] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_ae | 1520 | +0.0115 [+0.0033, +0.0196] | +0.0023 [+0.0000, +0.0045] |
| tabnet_ae8_dedup_5seeds | odds_elo_poisson_ae2 | 1520 | +0.0145 [+0.0072, +0.0219] | +0.0035 [+0.0016, +0.0054] |
| tabnet_ae8_dedup_5seeds | b365_preclosing_proportional | 1520 | +0.0285 [+0.0181, +0.0388] | +0.0080 [+0.0051, +0.0110] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_from_2020 | 1520 | +0.0198 [+0.0109, +0.0290] | +0.0047 [+0.0021, +0.0074] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_diag | 1520 | +0.0263 [+0.0157, +0.0374] | +0.0066 [+0.0033, +0.0103] |
| tabnet_pca8_dedup_5seeds | tabnet_odds_elo_5seeds | 1520 | -0.0083 [-0.0185, +0.0027] | -0.0035 [-0.0063, -0.0004] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_ae | 1520 | +0.0184 [+0.0096, +0.0276] | +0.0041 [+0.0016, +0.0067] |
| tabnet_pca8_dedup_5seeds | odds_elo_poisson_ae2 | 1520 | +0.0214 [+0.0122, +0.0307] | +0.0052 [+0.0028, +0.0078] |
| tabnet_pca8_dedup_5seeds | b365_preclosing_proportional | 1520 | +0.0354 [+0.0250, +0.0465] | +0.0098 [+0.0065, +0.0132] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_from_2020 | 1520 | -0.0013 [-0.0051, +0.0031] | -0.0002 [-0.0015, +0.0012] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_diag | 1520 | +0.0052 [-0.0025, +0.0135] | +0.0016 [-0.0009, +0.0044] |
| odds_elo_poisson_ae2_dedup | tabnet_odds_elo_5seeds | 1520 | -0.0294 [-0.0388, -0.0195] | -0.0084 [-0.0115, -0.0052] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_ae | 1520 | -0.0027 [-0.0071, +0.0022] | -0.0008 [-0.0023, +0.0007] |
| odds_elo_poisson_ae2_dedup | odds_elo_poisson_ae2 | 1520 | +0.0003 [-0.0030, +0.0041] | +0.0003 [-0.0007, +0.0015] |
| odds_elo_poisson_ae2_dedup | b365_preclosing_proportional | 1520 | +0.0143 [+0.0067, +0.0220] | +0.0048 [+0.0025, +0.0073] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_from_2020 | 1520 | +0.0017 [-0.0036, +0.0070] | +0.0006 [-0.0011, +0.0024] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_diag | 1520 | +0.0082 [-0.0006, +0.0171] | +0.0024 [-0.0003, +0.0054] |
| odds_elo_poisson_ae8_dedup | tabnet_odds_elo_5seeds | 1520 | -0.0265 [-0.0357, -0.0166] | -0.0076 [-0.0106, -0.0045] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_ae | 1520 | +0.0003 [-0.0030, +0.0036] | -0.0000 [-0.0010, +0.0010] |
| odds_elo_poisson_ae8_dedup | odds_elo_poisson_ae2 | 1520 | +0.0032 [-0.0014, +0.0080] | +0.0011 [-0.0003, +0.0026] |
| odds_elo_poisson_ae8_dedup | b365_preclosing_proportional | 1520 | +0.0173 [+0.0097, +0.0254] | +0.0056 [+0.0033, +0.0081] |
| tabnet_ae2_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 1520 | -0.0226 [-0.0338, -0.0120] | -0.0096 [-0.0130, -0.0062] |
| tabnet_ae4_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 1520 | -0.0205 [-0.0309, -0.0108] | -0.0085 [-0.0115, -0.0055] |
| tabnet_ae8_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 1520 | -0.0230 [-0.0355, -0.0112] | -0.0093 [-0.0129, -0.0059] |
| tabnet_pca8_dedup_5seeds | tabnet_dedup_odds_elo_5seeds | 1520 | -0.0161 [-0.0283, -0.0044] | -0.0076 [-0.0111, -0.0042] |
| tabnet_ae8_dedup_5seeds | tabnet_pca8_dedup_5seeds | 1520 | -0.0069 [-0.0154, +0.0018] | -0.0017 [-0.0041, +0.0004] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- tabnet_dedup_odds_elo_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_ae2_dedup_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_ae4_dedup_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_ae8_dedup_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_pca8_dedup_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae2_dedup: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_ae8_dedup: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
