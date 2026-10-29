# b2-16-match-stats: Do Football-Data match statistics from 2005/06 (rolling form, or a shots-on-target Elo) add to the odds-Elo score model? (retrospective)

Generated 2026-10-29T07:28:46.819554+00:00 by `python -m experiments.b2_harness b2-16-match-stats --stage retrospective`. Registered 2026-10-29 in commit `be4a1f6890`.

**Hypothesis.** User request after b2-15: use the raw Football-Data match statistics, which are complete for every season from 2005/06 (shots, shots on target, corners), so features can train on about 8 times the 2020/21+ rows that the 61 production features allow. Shots on target carry information about team strength beyond goals (grade B, xG and shot-based ratings, docs/domain_knowledge.md section 2), but the strongest documented upgrades are better ratings rather than more rolling stats (grade A, Hubacek et al. 2019), and b2-02 to b2-05 found that no rating built from results or xG adds to the odds Elo, which already prices past matches. A gain is therefore uncertain and likely small. Both forms are tested: rolling form features and a rating driven by shots on target.

**Decision rule.** Primary, per candidate: pooled development log-loss difference odds_elo_poisson_form minus odds_elo_poisson_diag, and odds_elo_poisson_sot_elo minus odds_elo_poisson_diag. If a CI lies entirely below zero, that candidate becomes the proposed production score model, to be agreed with the user as a separate step (live statistics pipeline, refit, benchmark rerun); if both do, the one with the lower pooled log loss. If neither does, production is unchanged. Secondary (descriptive, no production change): form_poisson and sot_elo_poisson minus odds_elo_poisson_diag (can the statistics alone match a rating built on odds?); tabnet_elo_stats_5seeds minus tabnet_elo_5seeds (do the statistics help TabNet with 2007/08+ training data?) and minus odds_elo_poisson_diag; every candidate minus odds_elo_lr and b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_form | 380 | 1.0208 | 0.2072 |
| odds_elo_poisson_sot_elo | 380 | 1.0201 | 0.2072 |
| form_poisson | 380 | 1.0326 | 0.2108 |
| sot_elo_poisson | 380 | 1.0248 | 0.2085 |
| tabnet_elo_stats_5seeds | 380 | 1.0254 | 0.2084 |
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| tabnet_elo_5seeds | 380 | 1.0294 | 0.2092 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_form | odds_elo_poisson_diag | 380 | -0.0009 [-0.0064, +0.0043] | -0.0005 [-0.0020, +0.0009] |
| odds_elo_poisson_form | tabnet_elo_5seeds | 380 | -0.0086 [-0.0185, +0.0007] | -0.0020 [-0.0044, +0.0003] |
| odds_elo_poisson_form | odds_elo_lr | 380 | -0.0032 [-0.0108, +0.0041] | -0.0014 [-0.0035, +0.0008] |
| odds_elo_poisson_form | b365_preclosing_proportional | 380 | +0.0022 [-0.0097, +0.0140] | +0.0015 [-0.0022, +0.0050] |
| odds_elo_poisson_sot_elo | odds_elo_poisson_diag | 380 | -0.0016 [-0.0070, +0.0040] | -0.0005 [-0.0023, +0.0013] |
| odds_elo_poisson_sot_elo | tabnet_elo_5seeds | 380 | -0.0093 [-0.0187, -0.0005] | -0.0020 [-0.0045, +0.0004] |
| odds_elo_poisson_sot_elo | odds_elo_lr | 380 | -0.0039 [-0.0113, +0.0032] | -0.0013 [-0.0035, +0.0008] |
| odds_elo_poisson_sot_elo | b365_preclosing_proportional | 380 | +0.0016 [-0.0100, +0.0126] | +0.0015 [-0.0021, +0.0049] |
| form_poisson | odds_elo_poisson_diag | 380 | +0.0109 [-0.0060, +0.0279] | +0.0030 [-0.0021, +0.0083] |
| form_poisson | tabnet_elo_5seeds | 380 | +0.0032 [-0.0172, +0.0239] | +0.0015 [-0.0045, +0.0078] |
| form_poisson | odds_elo_lr | 380 | +0.0086 [-0.0108, +0.0285] | +0.0022 [-0.0036, +0.0081] |
| form_poisson | b365_preclosing_proportional | 380 | +0.0141 [-0.0047, +0.0345] | +0.0050 [-0.0010, +0.0115] |
| sot_elo_poisson | odds_elo_poisson_diag | 380 | +0.0031 [-0.0165, +0.0238] | +0.0007 [-0.0058, +0.0075] |
| sot_elo_poisson | tabnet_elo_5seeds | 380 | -0.0046 [-0.0264, +0.0176] | -0.0008 [-0.0077, +0.0064] |
| sot_elo_poisson | odds_elo_lr | 380 | +0.0008 [-0.0201, +0.0225] | -0.0001 [-0.0069, +0.0067] |
| sot_elo_poisson | b365_preclosing_proportional | 380 | +0.0063 [-0.0144, +0.0268] | +0.0027 [-0.0042, +0.0094] |
| tabnet_elo_stats_5seeds | odds_elo_poisson_diag | 380 | +0.0037 [-0.0035, +0.0106] | +0.0006 [-0.0013, +0.0023] |
| tabnet_elo_stats_5seeds | tabnet_elo_5seeds | 380 | -0.0040 [-0.0111, +0.0026] | -0.0009 [-0.0028, +0.0010] |
| tabnet_elo_stats_5seeds | odds_elo_lr | 380 | +0.0014 [-0.0071, +0.0091] | -0.0002 [-0.0025, +0.0018] |
| tabnet_elo_stats_5seeds | b365_preclosing_proportional | 380 | +0.0069 [-0.0040, +0.0173] | +0.0026 [-0.0005, +0.0055] |
| form_poisson | sot_elo_poisson | 380 | +0.0078 [-0.0130, +0.0289] | +0.0023 [-0.0043, +0.0091] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
