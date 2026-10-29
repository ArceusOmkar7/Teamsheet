# b2-20-fotmob-context: Do all-competition fixture congestion, manager tenure or an expected-XI FotMob rating add to the production score model? (retrospective)

Generated 2026-10-29T15:56:10.642123+00:00 by `python -m experiments.b2_harness b2-20-fotmob-context --stage retrospective`. Registered 2026-10-29 in commit `565b6d904f`.

**Hypothesis.** User decision (29 Oct 2026) to test the inputs FotMob makes newly available. Congestion: b2-11 found league-only rest days add nothing (+0.0003), but European and cup matches were untestable then; fatigue from midweek matches is the plausible new information. Manager: new-manager effects are widely reported as mostly regression to the mean, so little is expected beyond the ratings. Expected-XI rating: b2-12's fitted plus-minus for the expected XI added nothing (+0.0013); FotMob ratings are a different, opaque player measure. The odds Elo already prices much of each, so any gain is expected to be small.

**Decision rule.** Primary, per input: pooled development log-loss difference of each of odds_sot_congestion_poisson, odds_sot_manager_poisson and odds_sot_xi_rating_poisson minus odds_sot_elo_poisson_from_2017. An input is proposed for production (a separate step agreed with the user: live features, refit, benchmark rerun) only if its CI lies entirely below zero and its point estimate against odds_elo_poisson_sot_elo (production, trained from 2007/08) is also below zero, since adopting it would shorten production's training window. If several qualify, odds_sot_all_context_poisson decides whether they are proposed together (only if its CI against the same-window reference is also below zero). Otherwise production is unchanged. Secondary (descriptive): odds_sot_all_context_poisson against the same-window reference; every candidate against odds_elo_poisson_sot_elo and b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_sot_congestion_poisson | 380 | 1.0224 | 0.2074 |
| odds_sot_manager_poisson | 380 | 1.0225 | 0.2076 |
| odds_sot_xi_rating_poisson | 380 | 1.0207 | 0.2071 |
| odds_sot_all_context_poisson | 380 | 1.0206 | 0.2069 |
| odds_sot_elo_poisson_from_2017 | 380 | 1.0225 | 0.2076 |
| odds_elo_poisson_sot_elo | 380 | 1.0201 | 0.2072 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_sot_congestion_poisson | odds_sot_elo_poisson_from_2017 | 380 | -0.0001 [-0.0040, +0.0039] | -0.0001 [-0.0015, +0.0012] |
| odds_sot_congestion_poisson | odds_elo_poisson_sot_elo | 380 | +0.0023 [-0.0044, +0.0081] | +0.0002 [-0.0014, +0.0017] |
| odds_sot_congestion_poisson | b365_preclosing_proportional | 380 | +0.0038 [-0.0077, +0.0148] | +0.0017 [-0.0019, +0.0050] |
| odds_sot_manager_poisson | odds_sot_elo_poisson_from_2017 | 380 | +0.0001 [-0.0009, +0.0011] | +0.0000 [-0.0002, +0.0002] |
| odds_sot_manager_poisson | odds_elo_poisson_sot_elo | 380 | +0.0024 [-0.0033, +0.0079] | +0.0003 [-0.0009, +0.0016] |
| odds_sot_manager_poisson | b365_preclosing_proportional | 380 | +0.0040 [-0.0072, +0.0144] | +0.0018 [-0.0016, +0.0049] |
| odds_sot_xi_rating_poisson | odds_sot_elo_poisson_from_2017 | 380 | -0.0017 [-0.0043, +0.0011] | -0.0005 [-0.0014, +0.0005] |
| odds_sot_xi_rating_poisson | odds_elo_poisson_sot_elo | 380 | +0.0006 [-0.0062, +0.0074] | -0.0002 [-0.0019, +0.0015] |
| odds_sot_xi_rating_poisson | b365_preclosing_proportional | 380 | +0.0022 [-0.0088, +0.0128] | +0.0013 [-0.0021, +0.0045] |
| odds_sot_all_context_poisson | odds_sot_elo_poisson_from_2017 | 380 | -0.0019 [-0.0071, +0.0035] | -0.0006 [-0.0024, +0.0011] |
| odds_sot_all_context_poisson | odds_elo_poisson_sot_elo | 380 | +0.0005 [-0.0071, +0.0078] | -0.0003 [-0.0023, +0.0015] |
| odds_sot_all_context_poisson | b365_preclosing_proportional | 380 | +0.0021 [-0.0092, +0.0129] | +0.0012 [-0.0024, +0.0045] |
| odds_sot_all_context_poisson | odds_sot_elo_poisson_from_2017 | 380 | -0.0019 [-0.0071, +0.0035] | -0.0006 [-0.0024, +0.0011] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
