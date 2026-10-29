# b2-16-match-stats: Do Football-Data match statistics from 2005/06 (rolling form, or a shots-on-target Elo) add to the odds-Elo score model? (development)

Generated 2026-10-29T07:19:13.235264+00:00 by `python -m experiments.b2_harness b2-16-match-stats --stage development`. Registered 2026-10-29 in commit `be4a1f6890`.

**Hypothesis.** User request after b2-15: use the raw Football-Data match statistics, which are complete for every season from 2005/06 (shots, shots on target, corners), so features can train on about 8 times the 2020/21+ rows that the 61 production features allow. Shots on target carry information about team strength beyond goals (grade B, xG and shot-based ratings, docs/domain_knowledge.md section 2), but the strongest documented upgrades are better ratings rather than more rolling stats (grade A, Hubacek et al. 2019), and b2-02 to b2-05 found that no rating built from results or xG adds to the odds Elo, which already prices past matches. A gain is therefore uncertain and likely small. Both forms are tested: rolling form features and a rating driven by shots on target.

**Decision rule.** Primary, per candidate: pooled development log-loss difference odds_elo_poisson_form minus odds_elo_poisson_diag, and odds_elo_poisson_sot_elo minus odds_elo_poisson_diag. If a CI lies entirely below zero, that candidate becomes the proposed production score model, to be agreed with the user as a separate step (live statistics pipeline, refit, benchmark rerun); if both do, the one with the lower pooled log loss. If neither does, production is unchanged. Secondary (descriptive, no production change): form_poisson and sot_elo_poisson minus odds_elo_poisson_diag (can the statistics alone match a rating built on odds?); tabnet_elo_stats_5seeds minus tabnet_elo_5seeds (do the statistics help TabNet with 2007/08+ training data?) and minus odds_elo_poisson_diag; every candidate minus odds_elo_lr and b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_form | 5700 | 0.9700 | 0.1979 |
| odds_elo_poisson_sot_elo | 5700 | 0.9663 | 0.1967 |
| form_poisson | 5700 | 0.9891 | 0.2040 |
| sot_elo_poisson | 5700 | 0.9764 | 0.1998 |
| tabnet_elo_stats_5seeds | 5700 | 0.9705 | 0.1976 |
| odds_elo_poisson_diag | 5700 | 0.9677 | 0.1972 |
| tabnet_elo_5seeds | 5700 | 0.9718 | 0.1978 |
| odds_elo_lr | 5700 | 0.9712 | 0.1977 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_form | odds_elo_poisson_diag | 5700 | +0.0023 [-0.0002, +0.0048] | +0.0007 [+0.0000, +0.0015] |
| odds_elo_poisson_form | tabnet_elo_5seeds | 5700 | -0.0018 [-0.0050, +0.0015] | +0.0001 [-0.0007, +0.0009] |
| odds_elo_poisson_form | odds_elo_lr | 5700 | -0.0012 [-0.0044, +0.0019] | +0.0002 [-0.0007, +0.0011] |
| odds_elo_poisson_form | b365_preclosing_proportional | 5700 | +0.0097 [+0.0064, +0.0130] | +0.0031 [+0.0022, +0.0041] |
| odds_elo_poisson_sot_elo | odds_elo_poisson_diag | 5700 | -0.0013 [-0.0025, -0.0001] | -0.0005 [-0.0008, -0.0001] |
| odds_elo_poisson_sot_elo | tabnet_elo_5seeds | 5700 | -0.0055 [-0.0081, -0.0028] | -0.0011 [-0.0017, -0.0005] |
| odds_elo_poisson_sot_elo | odds_elo_lr | 5700 | -0.0049 [-0.0068, -0.0027] | -0.0010 [-0.0015, -0.0005] |
| odds_elo_poisson_sot_elo | b365_preclosing_proportional | 5700 | +0.0060 [+0.0029, +0.0090] | +0.0019 [+0.0010, +0.0028] |
| form_poisson | odds_elo_poisson_diag | 5700 | +0.0214 [+0.0151, +0.0278] | +0.0068 [+0.0048, +0.0089] |
| form_poisson | tabnet_elo_5seeds | 5700 | +0.0173 [+0.0105, +0.0240] | +0.0062 [+0.0042, +0.0083] |
| form_poisson | odds_elo_lr | 5700 | +0.0179 [+0.0109, +0.0248] | +0.0063 [+0.0041, +0.0085] |
| form_poisson | b365_preclosing_proportional | 5700 | +0.0288 [+0.0229, +0.0345] | +0.0092 [+0.0073, +0.0111] |
| sot_elo_poisson | odds_elo_poisson_diag | 5700 | +0.0087 [+0.0038, +0.0139] | +0.0026 [+0.0011, +0.0042] |
| sot_elo_poisson | tabnet_elo_5seeds | 5700 | +0.0046 [-0.0010, +0.0104] | +0.0020 [+0.0004, +0.0037] |
| sot_elo_poisson | odds_elo_lr | 5700 | +0.0052 [-0.0004, +0.0109] | +0.0021 [+0.0004, +0.0038] |
| sot_elo_poisson | b365_preclosing_proportional | 5700 | +0.0161 [+0.0110, +0.0216] | +0.0050 [+0.0034, +0.0067] |
| tabnet_elo_stats_5seeds | odds_elo_poisson_diag | 5700 | +0.0028 [-0.0004, +0.0061] | +0.0004 [-0.0004, +0.0013] |
| tabnet_elo_stats_5seeds | tabnet_elo_5seeds | 5700 | -0.0013 [-0.0044, +0.0018] | -0.0002 [-0.0011, +0.0007] |
| tabnet_elo_stats_5seeds | odds_elo_lr | 5700 | -0.0007 [-0.0041, +0.0029] | -0.0001 [-0.0010, +0.0008] |
| tabnet_elo_stats_5seeds | b365_preclosing_proportional | 5700 | +0.0102 [+0.0063, +0.0141] | +0.0028 [+0.0018, +0.0040] |
| form_poisson | sot_elo_poisson | 5700 | +0.0127 [+0.0074, +0.0181] | +0.0042 [+0.0025, +0.0059] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_form: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson_sot_elo: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- form_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- sot_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabnet_elo_stats_5seeds: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
