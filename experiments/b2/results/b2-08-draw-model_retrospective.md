# b2-08-draw-model: Does a score-matrix draw model beat the multinomial odds-Elo logit? (retrospective)

Generated 2026-10-27T18:45:16.222487+00:00 by `python -m experiments.b2_harness b2-08-draw-model --stage retrospective`. Registered 2026-10-28 in commit `1c1319004b`.

**Hypothesis.** Independent Poisson score models under-predict draws, and 538 inflates the diagonal of its score matrix by about 9% (grade B); docs/domain_knowledge.md section 5 names a score matrix with a fitted draw parameter as the principled replacement for the production post-hoc draw_alpha. A Poisson score matrix on the odds-derived Elo with a fitted diagonal inflation should match or beat the multinomial odds-Elo logit, whose draw probability comes from a free intercept and slope.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_diag minus odds_elo_lr. If its paired 95% CI lies entirely below zero, the score-matrix model replaces the multinomial logit as the default B2 rating model and becomes the candidate replacement for the production draw_alpha (separate decision). If the CI includes zero or lies above it, the multinomial logit stays: its fitted draw term already replaces the post-hoc draw_alpha for probability forecasts, and draw_alpha stays only as the existing optional Macro-F1 decision rule. Secondary: odds_elo_poisson_diag minus odds_elo_poisson (does the inflation help a score model?), each minus b365_preclosing_proportional, the fitted d per season, and mean forecast draw probability against the observed draw rate (descriptive). The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_diag | 380 | 1.0217 | 0.2078 |
| odds_elo_poisson | 380 | 1.0241 | 0.2081 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_diag | odds_elo_lr | 380 | -0.0023 [-0.0067, +0.0023] | -0.0008 [-0.0021, +0.0006] |
| odds_elo_poisson_diag | b365_preclosing_proportional | 380 | +0.0032 [-0.0083, +0.0143] | +0.0020 [-0.0014, +0.0053] |
| odds_elo_poisson | odds_elo_lr | 380 | +0.0000 [-0.0071, +0.0067] | -0.0005 [-0.0017, +0.0007] |
| odds_elo_poisson | b365_preclosing_proportional | 380 | +0.0055 [-0.0053, +0.0158] | +0.0023 [-0.0011, +0.0055] |
| odds_elo_poisson_diag | odds_elo_poisson | 380 | -0.0023 [-0.0066, +0.0018] | -0.0003 [-0.0008, +0.0001] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
