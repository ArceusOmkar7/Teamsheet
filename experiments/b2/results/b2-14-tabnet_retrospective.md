# b2-14-tabnet: Does TabNet, on the 61 features, the 61 plus odds Elo, or Elo alone, beat the same inputs' learners or the odds-Elo score model? (retrospective)

Generated 2026-10-29T04:53:04.899515+00:00 by `python -m experiments.b2_harness b2-14-tabnet --stage retrospective`. Registered 2026-10-29 in commit `f725ea3536`.

**Hypothesis.** User request: try TabNet (Arik & Pfister, AAAI 2021; dreamquark-ai pytorch-tabnet) in several configurations, on the 61 production features with and without the odds Elo, and on Elo alone. TabNet's sequential sparse attention selects a few features per decision step, which might keep the odds-Elo signal while ignoring the noisy 61 features that make every other learner on them trail the one-covariate odds Elo (b2-06, b2-07). TabNet was listed as Phase 5C-1 but never run (experiments/run_phase5c.py has no TabNet code). Prior evidence on small tabular data (grade B: TabNet usually trails GBDTs and TabM) makes a win unlikely.

**Decision rule.** Primary, per candidate: pooled development log-loss difference candidate minus odds_elo_poisson_diag (the production score model). With nine candidates, an unadjusted 95% CI entirely below zero is exploratory: it does not change production and triggers a separate pre-registered confirmatory test of that one candidate on data not used here. If no candidate's CI lies entirely below zero, production is unchanged and the TabNet line is closed. Secondary, learner swap on the same inputs (descriptive, no production change): tabnet minus gbdt_ensemble; each tabnet_odds_elo variant minus gbdt_odds_elo_plus; tabnet_elo_from_2020 minus odds_elo_lr_from_2020; tabnet_elo minus odds_elo_lr. Also descriptive: each variant minus tabnet_odds_elo (does the one changed setting help?), tabnet_odds_elo minus tabnet (does the odds Elo help TabNet?), tabnet_elo minus tabnet_elo_from_2020 (longer history), every candidate minus b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabnet | 380 | 1.0370 | 0.2116 |
| tabnet_odds_elo | 380 | 1.0431 | 0.2133 |
| tabnet_odds_elo_wide | 380 | 1.0315 | 0.2098 |
| tabnet_odds_elo_sparse | 380 | 1.0580 | 0.2189 |
| tabnet_odds_elo_entmax | 380 | 1.0312 | 0.2100 |
| tabnet_odds_elo_pretrain | 380 | 1.0739 | 0.2168 |
| tabnet_odds_elo_5seeds | 380 | 1.0285 | 0.2090 |
| tabnet_elo_from_2020 | 380 | 1.0252 | 0.2080 |
| tabnet_elo | 380 | 1.0347 | 0.2105 |
| gbdt_ensemble | 380 | 1.0417 | 0.2125 |
| gbdt_odds_elo_plus | 380 | 1.0377 | 0.2111 |
| odds_elo_lr_from_2020 | 380 | 1.0256 | 0.2089 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabnet | gbdt_ensemble | 380 | -0.0047 [-0.0189, +0.0094] | -0.0010 [-0.0055, +0.0037] |
| tabnet | gbdt_odds_elo_plus | 380 | -0.0007 [-0.0151, +0.0137] | +0.0004 [-0.0042, +0.0051] |
| tabnet | odds_elo_lr_from_2020 | 380 | +0.0114 [-0.0054, +0.0280] | +0.0027 [-0.0027, +0.0082] |
| tabnet | odds_elo_lr | 380 | +0.0129 [-0.0075, +0.0327] | +0.0030 [-0.0031, +0.0090] |
| tabnet | odds_elo_poisson_diag | 380 | +0.0152 [-0.0028, +0.0337] | +0.0038 [-0.0019, +0.0098] |
| tabnet | b365_preclosing_proportional | 380 | +0.0184 [+0.0018, +0.0355] | +0.0058 [+0.0002, +0.0116] |
| tabnet_odds_elo | gbdt_ensemble | 380 | +0.0013 [-0.0243, +0.0261] | +0.0008 [-0.0059, +0.0071] |
| tabnet_odds_elo | gbdt_odds_elo_plus | 380 | +0.0054 [-0.0201, +0.0315] | +0.0022 [-0.0042, +0.0083] |
| tabnet_odds_elo | odds_elo_lr_from_2020 | 380 | +0.0175 [-0.0082, +0.0447] | +0.0044 [-0.0025, +0.0113] |
| tabnet_odds_elo | odds_elo_lr | 380 | +0.0190 [-0.0096, +0.0473] | +0.0047 [-0.0036, +0.0126] |
| tabnet_odds_elo | odds_elo_poisson_diag | 380 | +0.0213 [-0.0059, +0.0493] | +0.0056 [-0.0022, +0.0132] |
| tabnet_odds_elo | b365_preclosing_proportional | 380 | +0.0245 [-0.0020, +0.0511] | +0.0076 [-0.0000, +0.0149] |
| tabnet_odds_elo_wide | gbdt_ensemble | 380 | -0.0102 [-0.0355, +0.0148] | -0.0027 [-0.0103, +0.0048] |
| tabnet_odds_elo_wide | gbdt_odds_elo_plus | 380 | -0.0062 [-0.0306, +0.0182] | -0.0013 [-0.0088, +0.0062] |
| tabnet_odds_elo_wide | odds_elo_lr_from_2020 | 380 | +0.0059 [-0.0175, +0.0299] | +0.0009 [-0.0067, +0.0086] |
| tabnet_odds_elo_wide | odds_elo_lr | 380 | +0.0074 [-0.0196, +0.0346] | +0.0012 [-0.0071, +0.0101] |
| tabnet_odds_elo_wide | odds_elo_poisson_diag | 380 | +0.0097 [-0.0139, +0.0342] | +0.0021 [-0.0055, +0.0099] |
| tabnet_odds_elo_wide | b365_preclosing_proportional | 380 | +0.0129 [-0.0141, +0.0415] | +0.0041 [-0.0043, +0.0125] |
| tabnet_odds_elo_sparse | gbdt_ensemble | 380 | +0.0163 [-0.0026, +0.0359] | +0.0063 [-0.0001, +0.0130] |
| tabnet_odds_elo_sparse | gbdt_odds_elo_plus | 380 | +0.0203 [+0.0046, +0.0361] | +0.0077 [+0.0023, +0.0129] |
| tabnet_odds_elo_sparse | odds_elo_lr_from_2020 | 380 | +0.0324 [+0.0163, +0.0479] | +0.0100 [+0.0049, +0.0150] |
| tabnet_odds_elo_sparse | odds_elo_lr | 380 | +0.0340 [+0.0134, +0.0541] | +0.0103 [+0.0043, +0.0160] |
| tabnet_odds_elo_sparse | odds_elo_poisson_diag | 380 | +0.0363 [+0.0169, +0.0555] | +0.0111 [+0.0053, +0.0168] |
| tabnet_odds_elo_sparse | b365_preclosing_proportional | 380 | +0.0394 [+0.0237, +0.0553] | +0.0131 [+0.0082, +0.0181] |
| tabnet_odds_elo_entmax | gbdt_ensemble | 380 | -0.0105 [-0.0352, +0.0136] | -0.0025 [-0.0095, +0.0046] |
| tabnet_odds_elo_entmax | gbdt_odds_elo_plus | 380 | -0.0065 [-0.0327, +0.0191] | -0.0011 [-0.0084, +0.0064] |
| tabnet_odds_elo_entmax | odds_elo_lr_from_2020 | 380 | +0.0056 [-0.0245, +0.0336] | +0.0012 [-0.0079, +0.0096] |
| tabnet_odds_elo_entmax | odds_elo_lr | 380 | +0.0071 [-0.0261, +0.0368] | +0.0015 [-0.0077, +0.0103] |
| tabnet_odds_elo_entmax | odds_elo_poisson_diag | 380 | +0.0095 [-0.0218, +0.0374] | +0.0023 [-0.0067, +0.0107] |
| tabnet_odds_elo_entmax | b365_preclosing_proportional | 380 | +0.0126 [-0.0180, +0.0419] | +0.0043 [-0.0052, +0.0133] |
| tabnet_odds_elo_pretrain | gbdt_ensemble | 380 | +0.0322 [-0.0005, +0.0640] | +0.0043 [-0.0029, +0.0117] |
| tabnet_odds_elo_pretrain | gbdt_odds_elo_plus | 380 | +0.0362 [+0.0031, +0.0692] | +0.0057 [-0.0021, +0.0131] |
| tabnet_odds_elo_pretrain | odds_elo_lr_from_2020 | 380 | +0.0484 [+0.0145, +0.0825] | +0.0079 [+0.0000, +0.0155] |
| tabnet_odds_elo_pretrain | odds_elo_lr | 380 | +0.0499 [+0.0138, +0.0872] | +0.0082 [+0.0001, +0.0164] |
| tabnet_odds_elo_pretrain | odds_elo_poisson_diag | 380 | +0.0522 [+0.0174, +0.0889] | +0.0090 [+0.0013, +0.0169] |
| tabnet_odds_elo_pretrain | b365_preclosing_proportional | 380 | +0.0554 [+0.0201, +0.0922] | +0.0111 [+0.0028, +0.0193] |
| tabnet_odds_elo_5seeds | gbdt_ensemble | 380 | -0.0132 [-0.0264, +0.0007] | -0.0035 [-0.0079, +0.0011] |
| tabnet_odds_elo_5seeds | gbdt_odds_elo_plus | 380 | -0.0091 [-0.0210, +0.0028] | -0.0022 [-0.0057, +0.0014] |
| tabnet_odds_elo_5seeds | odds_elo_lr_from_2020 | 380 | +0.0030 [-0.0095, +0.0149] | +0.0001 [-0.0035, +0.0037] |
| tabnet_odds_elo_5seeds | odds_elo_lr | 380 | +0.0045 [-0.0128, +0.0204] | +0.0004 [-0.0046, +0.0054] |
| tabnet_odds_elo_5seeds | odds_elo_poisson_diag | 380 | +0.0068 [-0.0081, +0.0205] | +0.0012 [-0.0032, +0.0055] |
| tabnet_odds_elo_5seeds | b365_preclosing_proportional | 380 | +0.0100 [-0.0048, +0.0251] | +0.0032 [-0.0016, +0.0080] |
| tabnet_elo_from_2020 | gbdt_ensemble | 380 | -0.0165 [-0.0358, +0.0038] | -0.0045 [-0.0105, +0.0013] |
| tabnet_elo_from_2020 | gbdt_odds_elo_plus | 380 | -0.0125 [-0.0272, +0.0026] | -0.0032 [-0.0076, +0.0011] |
| tabnet_elo_from_2020 | odds_elo_lr_from_2020 | 380 | -0.0004 [-0.0098, +0.0092] | -0.0009 [-0.0036, +0.0017] |
| tabnet_elo_from_2020 | odds_elo_lr | 380 | +0.0012 [-0.0145, +0.0151] | -0.0006 [-0.0046, +0.0033] |
| tabnet_elo_from_2020 | odds_elo_poisson_diag | 380 | +0.0035 [-0.0099, +0.0148] | +0.0002 [-0.0032, +0.0034] |
| tabnet_elo_from_2020 | b365_preclosing_proportional | 380 | +0.0066 [-0.0073, +0.0197] | +0.0022 [-0.0020, +0.0061] |
| tabnet_elo | gbdt_ensemble | 380 | -0.0070 [-0.0256, +0.0142] | -0.0020 [-0.0078, +0.0040] |
| tabnet_elo | gbdt_odds_elo_plus | 380 | -0.0029 [-0.0193, +0.0137] | -0.0007 [-0.0052, +0.0040] |
| tabnet_elo | odds_elo_lr_from_2020 | 380 | +0.0092 [-0.0035, +0.0220] | +0.0016 [-0.0014, +0.0046] |
| tabnet_elo | odds_elo_lr | 380 | +0.0107 [-0.0008, +0.0223] | +0.0019 [-0.0003, +0.0042] |
| tabnet_elo | odds_elo_poisson_diag | 380 | +0.0130 [+0.0012, +0.0250] | +0.0027 [+0.0000, +0.0057] |
| tabnet_elo | b365_preclosing_proportional | 380 | +0.0162 [+0.0037, +0.0284] | +0.0047 [+0.0012, +0.0082] |
| tabnet_odds_elo | tabnet | 380 | +0.0061 [-0.0177, +0.0301] | +0.0017 [-0.0044, +0.0081] |
| tabnet_odds_elo_wide | tabnet_odds_elo | 380 | -0.0116 [-0.0419, +0.0162] | -0.0035 [-0.0113, +0.0043] |
| tabnet_odds_elo_sparse | tabnet_odds_elo | 380 | +0.0149 [-0.0181, +0.0463] | +0.0056 [-0.0032, +0.0138] |
| tabnet_odds_elo_entmax | tabnet_odds_elo | 380 | -0.0119 [-0.0427, +0.0191] | -0.0033 [-0.0120, +0.0053] |
| tabnet_odds_elo_pretrain | tabnet_odds_elo | 380 | +0.0309 [-0.0062, +0.0674] | +0.0035 [-0.0052, +0.0115] |
| tabnet_odds_elo_5seeds | tabnet_odds_elo | 380 | -0.0145 [-0.0339, +0.0035] | -0.0043 [-0.0091, +0.0006] |
| tabnet_elo | tabnet_elo_from_2020 | 380 | +0.0096 [-0.0031, +0.0229] | +0.0025 [-0.0011, +0.0062] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
