# b2-20-fotmob-context: Do all-competition fixture congestion, manager tenure or an expected-XI FotMob rating add to the production score model? (development)

Generated 2026-10-29T15:55:12.664232+00:00 by `python -m experiments.b2_harness b2-20-fotmob-context --stage development`. Registered 2026-10-29 in commit `565b6d904f`.

**Hypothesis.** User decision (29 Oct 2026) to test the inputs FotMob makes newly available. Congestion: b2-11 found league-only rest days add nothing (+0.0003), but European and cup matches were untestable then; fatigue from midweek matches is the plausible new information. Manager: new-manager effects are widely reported as mostly regression to the mean, so little is expected beyond the ratings. Expected-XI rating: b2-12's fitted plus-minus for the expected XI added nothing (+0.0013); FotMob ratings are a different, opaque player measure. The odds Elo already prices much of each, so any gain is expected to be small.

**Decision rule.** Primary, per input: pooled development log-loss difference of each of odds_sot_congestion_poisson, odds_sot_manager_poisson and odds_sot_xi_rating_poisson minus odds_sot_elo_poisson_from_2017. An input is proposed for production (a separate step agreed with the user: live features, refit, benchmark rerun) only if its CI lies entirely below zero and its point estimate against odds_elo_poisson_sot_elo (production, trained from 2007/08) is also below zero, since adopting it would shorten production's training window. If several qualify, odds_sot_all_context_poisson decides whether they are proposed together (only if its CI against the same-window reference is also below zero). Otherwise production is unchanged. Secondary (descriptive): odds_sot_all_context_poisson against the same-window reference; every candidate against odds_elo_poisson_sot_elo and b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_sot_congestion_poisson | 2660 | 0.9598 | 0.1982 |
| odds_sot_manager_poisson | 2660 | 0.9596 | 0.1981 |
| odds_sot_xi_rating_poisson | 2660 | 0.9594 | 0.1980 |
| odds_sot_all_context_poisson | 2660 | 0.9602 | 0.1982 |
| odds_sot_elo_poisson_from_2017 | 2660 | 0.9593 | 0.1980 |
| odds_elo_poisson_sot_elo | 2660 | 0.9587 | 0.1979 |
| b365_preclosing_proportional | 2660 | 0.9509 | 0.1953 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_sot_congestion_poisson | odds_sot_elo_poisson_from_2017 | 2660 | +0.0005 [-0.0008, +0.0018] | +0.0001 [-0.0003, +0.0006] |
| odds_sot_congestion_poisson | odds_elo_poisson_sot_elo | 2660 | +0.0011 [-0.0017, +0.0037] | +0.0003 [-0.0005, +0.0010] |
| odds_sot_congestion_poisson | b365_preclosing_proportional | 2660 | +0.0089 [+0.0042, +0.0139] | +0.0028 [+0.0015, +0.0042] |
| odds_sot_manager_poisson | odds_sot_elo_poisson_from_2017 | 2660 | +0.0003 [-0.0007, +0.0012] | +0.0001 [-0.0002, +0.0004] |
| odds_sot_manager_poisson | odds_elo_poisson_sot_elo | 2660 | +0.0009 [-0.0017, +0.0033] | +0.0002 [-0.0005, +0.0008] |
| odds_sot_manager_poisson | b365_preclosing_proportional | 2660 | +0.0087 [+0.0041, +0.0133] | +0.0028 [+0.0014, +0.0042] |
| odds_sot_xi_rating_poisson | odds_sot_elo_poisson_from_2017 | 2660 | +0.0000 [-0.0009, +0.0010] | -0.0000 [-0.0004, +0.0003] |
| odds_sot_xi_rating_poisson | odds_elo_poisson_sot_elo | 2660 | +0.0006 [-0.0020, +0.0031] | +0.0001 [-0.0006, +0.0007] |
| odds_sot_xi_rating_poisson | b365_preclosing_proportional | 2660 | +0.0084 [+0.0041, +0.0131] | +0.0027 [+0.0014, +0.0040] |
| odds_sot_all_context_poisson | odds_sot_elo_poisson_from_2017 | 2660 | +0.0008 [-0.0010, +0.0028] | +0.0002 [-0.0004, +0.0008] |
| odds_sot_all_context_poisson | odds_elo_poisson_sot_elo | 2660 | +0.0015 [-0.0017, +0.0045] | +0.0003 [-0.0006, +0.0012] |
| odds_sot_all_context_poisson | b365_preclosing_proportional | 2660 | +0.0092 [+0.0044, +0.0142] | +0.0029 [+0.0015, +0.0043] |
| odds_sot_all_context_poisson | odds_sot_elo_poisson_from_2017 | 2660 | +0.0008 [-0.0010, +0.0028] | +0.0002 [-0.0004, +0.0008] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_sot_congestion_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_sot_manager_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_sot_xi_rating_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_sot_all_context_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
