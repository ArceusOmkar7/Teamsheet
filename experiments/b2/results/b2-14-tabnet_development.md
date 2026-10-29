# b2-14-tabnet: Does TabNet, on the 61 features, the 61 plus odds Elo, or Elo alone, beat the same inputs' learners or the odds-Elo score model? (development)

Generated 2026-10-29T04:48:13.517912+00:00 by `python -m experiments.b2_harness b2-14-tabnet --stage development`. Registered 2026-10-29 in commit `f725ea3536`.

**Hypothesis.** User request: try TabNet (Arik & Pfister, AAAI 2021; dreamquark-ai pytorch-tabnet) in several configurations, on the 61 production features with and without the odds Elo, and on Elo alone. TabNet's sequential sparse attention selects a few features per decision step, which might keep the odds-Elo signal while ignoring the noisy 61 features that make every other learner on them trail the one-covariate odds Elo (b2-06, b2-07). TabNet was listed as Phase 5C-1 but never run (experiments/run_phase5c.py has no TabNet code). Prior evidence on small tabular data (grade B: TabNet usually trails GBDTs and TabM) makes a win unlikely.

**Decision rule.** Primary, per candidate: pooled development log-loss difference candidate minus odds_elo_poisson_diag (the production score model). With nine candidates, an unadjusted 95% CI entirely below zero is exploratory: it does not change production and triggers a separate pre-registered confirmatory test of that one candidate on data not used here. If no candidate's CI lies entirely below zero, production is unchanged and the TabNet line is closed. Secondary, learner swap on the same inputs (descriptive, no production change): tabnet minus gbdt_ensemble; each tabnet_odds_elo variant minus gbdt_odds_elo_plus; tabnet_elo_from_2020 minus odds_elo_lr_from_2020; tabnet_elo minus odds_elo_lr. Also descriptive: each variant minus tabnet_odds_elo (does the one changed setting help?), tabnet_odds_elo minus tabnet (does the odds Elo help TabNet?), tabnet_elo minus tabnet_elo_from_2020 (longer history), every candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabnet | 1520 | 1.0550 | 0.2195 |
| tabnet_odds_elo | 1520 | 1.0441 | 0.2217 |
| tabnet_odds_elo_wide | 1520 | 1.0630 | 0.2205 |
| tabnet_odds_elo_sparse | 1520 | 1.0534 | 0.2214 |
| tabnet_odds_elo_entmax | 1520 | 1.0443 | 0.2166 |
| tabnet_odds_elo_pretrain | 1520 | 1.0529 | 0.2150 |
| tabnet_odds_elo_5seeds | 1520 | 0.9896 | 0.2055 |
| tabnet_elo_from_2020 | 1520 | 0.9789 | 0.2006 |
| tabnet_elo | 1520 | 0.9603 | 0.1967 |
| gbdt_ensemble | 1520 | 0.9850 | 0.2038 |
| gbdt_odds_elo_plus | 1520 | 0.9784 | 0.2015 |
| odds_elo_lr_from_2020 | 1520 | 0.9650 | 0.1981 |
| odds_elo_lr | 1520 | 0.9557 | 0.1956 |
| odds_elo_poisson_diag | 1520 | 0.9550 | 0.1955 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabnet | gbdt_ensemble | 1520 | +0.0701 [+0.0480, +0.0940] | +0.0157 [+0.0109, +0.0208] |
| tabnet | gbdt_odds_elo_plus | 1520 | +0.0767 [+0.0540, +0.1013] | +0.0180 [+0.0127, +0.0233] |
| tabnet | odds_elo_lr_from_2020 | 1520 | +0.0901 [+0.0649, +0.1178] | +0.0214 [+0.0146, +0.0280] |
| tabnet | odds_elo_lr | 1520 | +0.0993 [+0.0726, +0.1298] | +0.0239 [+0.0171, +0.0313] |
| tabnet | odds_elo_poisson_diag | 1520 | +0.1001 [+0.0737, +0.1297] | +0.0240 [+0.0174, +0.0312] |
| tabnet | b365_preclosing_proportional | 1520 | +0.1092 [+0.0828, +0.1395] | +0.0272 [+0.0209, +0.0340] |
| tabnet_odds_elo | gbdt_ensemble | 1520 | +0.0591 [+0.0416, +0.0779] | +0.0179 [+0.0126, +0.0232] |
| tabnet_odds_elo | gbdt_odds_elo_plus | 1520 | +0.0657 [+0.0483, +0.0842] | +0.0202 [+0.0148, +0.0257] |
| tabnet_odds_elo | odds_elo_lr_from_2020 | 1520 | +0.0792 [+0.0598, +0.0983] | +0.0236 [+0.0175, +0.0296] |
| tabnet_odds_elo | odds_elo_lr | 1520 | +0.0884 [+0.0656, +0.1119] | +0.0261 [+0.0191, +0.0330] |
| tabnet_odds_elo | odds_elo_poisson_diag | 1520 | +0.0892 [+0.0669, +0.1120] | +0.0262 [+0.0196, +0.0329] |
| tabnet_odds_elo | b365_preclosing_proportional | 1520 | +0.0983 [+0.0764, +0.1211] | +0.0294 [+0.0228, +0.0361] |
| tabnet_odds_elo_wide | gbdt_ensemble | 1520 | +0.0781 [+0.0512, +0.1062] | +0.0167 [+0.0105, +0.0231] |
| tabnet_odds_elo_wide | gbdt_odds_elo_plus | 1520 | +0.0846 [+0.0581, +0.1128] | +0.0190 [+0.0129, +0.0253] |
| tabnet_odds_elo_wide | odds_elo_lr_from_2020 | 1520 | +0.0981 [+0.0710, +0.1279] | +0.0224 [+0.0163, +0.0290] |
| tabnet_odds_elo_wide | odds_elo_lr | 1520 | +0.1073 [+0.0774, +0.1405] | +0.0249 [+0.0176, +0.0323] |
| tabnet_odds_elo_wide | odds_elo_poisson_diag | 1520 | +0.1081 [+0.0783, +0.1408] | +0.0250 [+0.0182, +0.0322] |
| tabnet_odds_elo_wide | b365_preclosing_proportional | 1520 | +0.1172 [+0.0869, +0.1489] | +0.0282 [+0.0214, +0.0352] |
| tabnet_odds_elo_sparse | gbdt_ensemble | 1520 | +0.0685 [+0.0413, +0.1022] | +0.0176 [+0.0118, +0.0236] |
| tabnet_odds_elo_sparse | gbdt_odds_elo_plus | 1520 | +0.0750 [+0.0478, +0.1089] | +0.0199 [+0.0137, +0.0261] |
| tabnet_odds_elo_sparse | odds_elo_lr_from_2020 | 1520 | +0.0885 [+0.0595, +0.1230] | +0.0233 [+0.0164, +0.0304] |
| tabnet_odds_elo_sparse | odds_elo_lr | 1520 | +0.0977 [+0.0670, +0.1356] | +0.0258 [+0.0186, +0.0336] |
| tabnet_odds_elo_sparse | odds_elo_poisson_diag | 1520 | +0.0985 [+0.0686, +0.1353] | +0.0259 [+0.0189, +0.0335] |
| tabnet_odds_elo_sparse | b365_preclosing_proportional | 1520 | +0.1076 [+0.0782, +0.1434] | +0.0291 [+0.0220, +0.0363] |
| tabnet_odds_elo_entmax | gbdt_ensemble | 1520 | +0.0593 [+0.0381, +0.0826] | +0.0129 [+0.0082, +0.0174] |
| tabnet_odds_elo_entmax | gbdt_odds_elo_plus | 1520 | +0.0659 [+0.0444, +0.0893] | +0.0151 [+0.0101, +0.0199] |
| tabnet_odds_elo_entmax | odds_elo_lr_from_2020 | 1520 | +0.0793 [+0.0553, +0.1050] | +0.0185 [+0.0128, +0.0241] |
| tabnet_odds_elo_entmax | odds_elo_lr | 1520 | +0.0886 [+0.0639, +0.1150] | +0.0210 [+0.0148, +0.0274] |
| tabnet_odds_elo_entmax | odds_elo_poisson_diag | 1520 | +0.0893 [+0.0648, +0.1156] | +0.0211 [+0.0151, +0.0275] |
| tabnet_odds_elo_entmax | b365_preclosing_proportional | 1520 | +0.0984 [+0.0748, +0.1241] | +0.0243 [+0.0185, +0.0303] |
| tabnet_odds_elo_pretrain | gbdt_ensemble | 1520 | +0.0679 [+0.0415, +0.0958] | +0.0112 [+0.0057, +0.0166] |
| tabnet_odds_elo_pretrain | gbdt_odds_elo_plus | 1520 | +0.0745 [+0.0477, +0.1022] | +0.0134 [+0.0078, +0.0189] |
| tabnet_odds_elo_pretrain | odds_elo_lr_from_2020 | 1520 | +0.0879 [+0.0590, +0.1171] | +0.0169 [+0.0106, +0.0228] |
| tabnet_odds_elo_pretrain | odds_elo_lr | 1520 | +0.0972 [+0.0669, +0.1269] | +0.0194 [+0.0126, +0.0257] |
| tabnet_odds_elo_pretrain | odds_elo_poisson_diag | 1520 | +0.0979 [+0.0683, +0.1274] | +0.0195 [+0.0128, +0.0258] |
| tabnet_odds_elo_pretrain | b365_preclosing_proportional | 1520 | +0.1070 [+0.0775, +0.1362] | +0.0227 [+0.0163, +0.0290] |
| tabnet_odds_elo_5seeds | gbdt_ensemble | 1520 | +0.0046 [-0.0041, +0.0138] | +0.0018 [-0.0011, +0.0048] |
| tabnet_odds_elo_5seeds | gbdt_odds_elo_plus | 1520 | +0.0112 [+0.0031, +0.0196] | +0.0040 [+0.0013, +0.0066] |
| tabnet_odds_elo_5seeds | odds_elo_lr_from_2020 | 1520 | +0.0246 [+0.0143, +0.0343] | +0.0074 [+0.0040, +0.0107] |
| tabnet_odds_elo_5seeds | odds_elo_lr | 1520 | +0.0339 [+0.0203, +0.0479] | +0.0099 [+0.0057, +0.0144] |
| tabnet_odds_elo_5seeds | odds_elo_poisson_diag | 1520 | +0.0346 [+0.0224, +0.0476] | +0.0101 [+0.0062, +0.0142] |
| tabnet_odds_elo_5seeds | b365_preclosing_proportional | 1520 | +0.0438 [+0.0314, +0.0562] | +0.0132 [+0.0096, +0.0171] |
| tabnet_elo_from_2020 | gbdt_ensemble | 1520 | -0.0061 [-0.0191, +0.0075] | -0.0031 [-0.0070, +0.0008] |
| tabnet_elo_from_2020 | gbdt_odds_elo_plus | 1520 | +0.0005 [-0.0096, +0.0113] | -0.0009 [-0.0039, +0.0021] |
| tabnet_elo_from_2020 | odds_elo_lr_from_2020 | 1520 | +0.0139 [+0.0068, +0.0215] | +0.0025 [+0.0010, +0.0041] |
| tabnet_elo_from_2020 | odds_elo_lr | 1520 | +0.0232 [+0.0110, +0.0351] | +0.0050 [+0.0017, +0.0086] |
| tabnet_elo_from_2020 | odds_elo_poisson_diag | 1520 | +0.0239 [+0.0128, +0.0352] | +0.0051 [+0.0020, +0.0085] |
| tabnet_elo_from_2020 | b365_preclosing_proportional | 1520 | +0.0330 [+0.0221, +0.0442] | +0.0083 [+0.0053, +0.0116] |
| tabnet_elo | gbdt_ensemble | 1520 | -0.0247 [-0.0399, -0.0105] | -0.0070 [-0.0115, -0.0028] |
| tabnet_elo | gbdt_odds_elo_plus | 1520 | -0.0181 [-0.0306, -0.0064] | -0.0048 [-0.0085, -0.0013] |
| tabnet_elo | odds_elo_lr_from_2020 | 1520 | -0.0047 [-0.0153, +0.0056] | -0.0014 [-0.0041, +0.0014] |
| tabnet_elo | odds_elo_lr | 1520 | +0.0046 [-0.0007, +0.0100] | +0.0011 [-0.0001, +0.0024] |
| tabnet_elo | odds_elo_poisson_diag | 1520 | +0.0053 [+0.0005, +0.0101] | +0.0013 [+0.0001, +0.0024] |
| tabnet_elo | b365_preclosing_proportional | 1520 | +0.0145 [+0.0078, +0.0208] | +0.0045 [+0.0026, +0.0063] |
| tabnet_odds_elo | tabnet | 1520 | -0.0109 [-0.0385, +0.0145] | +0.0022 [-0.0044, +0.0086] |
| tabnet_odds_elo_wide | tabnet_odds_elo | 1520 | +0.0189 [-0.0102, +0.0505] | -0.0012 [-0.0088, +0.0067] |
| tabnet_odds_elo_sparse | tabnet_odds_elo | 1520 | +0.0093 [-0.0220, +0.0445] | -0.0003 [-0.0070, +0.0068] |
| tabnet_odds_elo_entmax | tabnet_odds_elo | 1520 | +0.0001 [-0.0252, +0.0262] | -0.0051 [-0.0111, +0.0008] |
| tabnet_odds_elo_pretrain | tabnet_odds_elo | 1520 | +0.0088 [-0.0212, +0.0387] | -0.0067 [-0.0135, -0.0001] |
| tabnet_odds_elo_5seeds | tabnet_odds_elo | 1520 | -0.0545 [-0.0692, -0.0406] | -0.0161 [-0.0205, -0.0119] |
| tabnet_elo | tabnet_elo_from_2020 | 1520 | -0.0186 [-0.0304, -0.0073] | -0.0039 [-0.0072, -0.0007] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- tabnet: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_odds_elo: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_odds_elo_wide: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_odds_elo_sparse: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_odds_elo_entmax: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_odds_elo_pretrain: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_odds_elo_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_elo_from_2020: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_elo: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
