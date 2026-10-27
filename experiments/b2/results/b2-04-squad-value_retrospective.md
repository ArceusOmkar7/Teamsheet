# b2-04-squad-value: Transfermarkt squad market value as a rating covariate (retrospective)

Generated 2026-10-27T17:41:07.057458+00:00 by `python -m experiments.b2_harness b2-04-squad-value --stage retrospective`. Registered 2026-10-27 in commit `1b07fa92e4`.

**Hypothesis.** Squad market value carries information about team strength that results- and odds-based ratings learn slowly, especially after summer transfers and for promoted clubs (538: preseason Transfermarkt value improved RPS by 0.0011, grade B; Peeters 2018, grade B). Adding the log home/away squad-value ratio to the b2-03 default rating (odds-derived Elo) should lower log loss. Inside the market-anchored stack no gain is expected (b2-02/b2-03).

**Decision rule.** Primary: pooled development log-loss difference odds_elo_value_lr minus odds_elo_lr. If its paired 95% CI lies entirely below zero, squad value joins the default covariate set for later B2 experiments (learner swap) and becomes a candidate production feature, subject to a separate production decision that weighs the Transfermarkt terms. If the CI includes zero, squad value is not added. Secondary: value_lr minus odds_elo_lr (standalone strength of value alone), and anchored_b365_odds_elo_value_lr minus b365_preclosing_proportional (added value over odds). The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_value_lr | 380 | 1.0251 | 0.2089 |
| value_lr | 380 | 1.0441 | 0.2153 |
| anchored_b365_odds_elo_value_lr | 380 | 1.0194 | 0.2060 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_value_lr | odds_elo_lr | 380 | +0.0011 [-0.0002, +0.0023] | +0.0003 [-0.0001, +0.0007] |
| odds_elo_value_lr | b365_preclosing_proportional | 380 | +0.0065 [-0.0053, +0.0187] | +0.0031 [-0.0005, +0.0066] |
| value_lr | odds_elo_lr | 380 | +0.0201 [+0.0044, +0.0345] | +0.0067 [+0.0016, +0.0114] |
| value_lr | b365_preclosing_proportional | 380 | +0.0256 [+0.0063, +0.0440] | +0.0096 [+0.0033, +0.0156] |
| anchored_b365_odds_elo_value_lr | odds_elo_lr | 380 | -0.0047 [-0.0169, +0.0075] | -0.0026 [-0.0059, +0.0009] |
| anchored_b365_odds_elo_value_lr | b365_preclosing_proportional | 380 | +0.0008 [-0.0006, +0.0022] | +0.0003 [-0.0002, +0.0007] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
