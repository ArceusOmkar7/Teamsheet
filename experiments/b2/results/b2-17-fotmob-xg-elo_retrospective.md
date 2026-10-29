# b2-17-fotmob-xg-elo: Do FotMob xG or xG-on-target ratings add to the production score model? (retrospective)

Generated 2026-10-29T14:49:29.973546+00:00 by `python -m experiments.b2_harness b2-17-fotmob-xg-elo --stage retrospective`. Registered 2026-10-29 in commit `17b0c6da9b`.

**Hypothesis.** User request (29 Oct 2026): train with the richer FotMob data, FotMob xG and xGOT ratings first. xG predicts future performance better than results (grade B, docs/domain_knowledge.md section 2), but b2-05 found an Understat xG Elo adds nothing to the odds Elo (-0.0006 [-0.0026, +0.0014]), while b2-16 found a shots-on-target Elo adds a little (-0.0013 [-0.0025, -0.0001]) and became production. xG on target (xGOT) prices where a shot was placed, which neither xG nor shot counts carry, so it is the more plausible addition. A gain is uncertain and likely small, and the short window makes it hard to detect.

**Decision rule.** Primary, per candidate: pooled development log-loss difference odds_sot_fm_xg_elo_poisson minus odds_sot_elo_poisson_from_2021, and odds_sot_fm_xgot_elo_poisson minus odds_sot_elo_poisson_from_2021. A candidate is proposed for production (a separate step agreed with the user: live FotMob ratings, refit, benchmark rerun) only if its CI lies entirely below zero and its point estimate against odds_elo_poisson_sot_elo (the production model, trained from 2007/08) is also below zero, since adopting it would shorten production's training window. If both qualify, the one with the lower pooled log loss. Otherwise production is unchanged. Secondary (descriptive): fm_xg_elo_poisson and fm_xgot_elo_poisson minus odds_sot_elo_poisson_from_2021 and against each other; every candidate minus odds_elo_poisson_sot_elo and b365_preclosing_proportional. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_sot_fm_xg_elo_poisson | 380 | 1.0239 | 0.2082 |
| odds_sot_fm_xgot_elo_poisson | 380 | 1.0241 | 0.2081 |
| fm_xg_elo_poisson | 380 | 1.0265 | 0.2091 |
| fm_xgot_elo_poisson | 380 | 1.0373 | 0.2125 |
| odds_sot_elo_poisson_from_2021 | 380 | 1.0225 | 0.2077 |
| odds_elo_poisson_sot_elo | 380 | 1.0201 | 0.2072 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_sot_fm_xg_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0014 [-0.0084, +0.0111] | +0.0006 [-0.0028, +0.0039] |
| odds_sot_fm_xg_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0038 [-0.0080, +0.0152] | +0.0010 [-0.0028, +0.0048] |
| odds_sot_fm_xg_elo_poisson | b365_preclosing_proportional | 380 | +0.0053 [-0.0070, +0.0180] | +0.0025 [-0.0015, +0.0067] |
| odds_sot_fm_xgot_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0015 [-0.0003, +0.0036] | +0.0005 [-0.0002, +0.0011] |
| odds_sot_fm_xgot_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0040 [-0.0024, +0.0096] | +0.0009 [-0.0008, +0.0025] |
| odds_sot_fm_xgot_elo_poisson | b365_preclosing_proportional | 380 | +0.0055 [-0.0054, +0.0161] | +0.0024 [-0.0011, +0.0058] |
| fm_xg_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0040 [-0.0080, +0.0158] | +0.0014 [-0.0027, +0.0053] |
| fm_xg_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0064 [-0.0077, +0.0196] | +0.0018 [-0.0028, +0.0064] |
| fm_xg_elo_poisson | b365_preclosing_proportional | 380 | +0.0080 [-0.0063, +0.0226] | +0.0033 [-0.0014, +0.0081] |
| fm_xgot_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0148 [+0.0018, +0.0283] | +0.0048 [+0.0003, +0.0094] |
| fm_xgot_elo_poisson | odds_elo_poisson_sot_elo | 380 | +0.0172 [+0.0025, +0.0323] | +0.0052 [+0.0001, +0.0104] |
| fm_xgot_elo_poisson | b365_preclosing_proportional | 380 | +0.0188 [+0.0029, +0.0351] | +0.0067 [+0.0011, +0.0124] |
| fm_xg_elo_poisson | fm_xgot_elo_poisson | 380 | -0.0108 [-0.0220, -0.0001] | -0.0034 [-0.0074, +0.0004] |
| fm_xg_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0040 [-0.0080, +0.0158] | +0.0014 [-0.0027, +0.0053] |
| fm_xgot_elo_poisson | odds_sot_elo_poisson_from_2021 | 380 | +0.0148 [+0.0018, +0.0283] | +0.0048 [+0.0003, +0.0094] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
