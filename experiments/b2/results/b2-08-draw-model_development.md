# b2-08-draw-model: Does a score-matrix draw model beat the multinomial odds-Elo logit? (development)

Generated 2026-10-27T18:44:37.150865+00:00 by `python -m experiments.b2_harness b2-08-draw-model --stage development`. Registered 2026-10-28 in commit `1c1319004b`.

**Hypothesis.** Independent Poisson score models under-predict draws, and 538 inflates the diagonal of its score matrix by about 9% (grade B); docs/domain_knowledge.md section 5 names a score matrix with a fitted draw parameter as the principled replacement for the production post-hoc draw_alpha. A Poisson score matrix on the odds-derived Elo with a fitted diagonal inflation should match or beat the multinomial odds-Elo logit, whose draw probability comes from a free intercept and slope.

**Decision rule.** Primary: pooled development log-loss difference odds_elo_poisson_diag minus odds_elo_lr. If its paired 95% CI lies entirely below zero, the score-matrix model replaces the multinomial logit as the default B2 rating model and becomes the candidate replacement for the production draw_alpha (separate decision). If the CI includes zero or lies above it, the multinomial logit stays: its fitted draw term already replaces the post-hoc draw_alpha for probability forecasts, and draw_alpha stays only as the existing optional Macro-F1 decision rule. Secondary: odds_elo_poisson_diag minus odds_elo_poisson (does the inflation help a score model?), each minus b365_preclosing_proportional, the fitted d per season, and mean forecast draw probability against the observed draw rate (descriptive). The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| odds_elo_poisson_diag | 5700 | 0.9677 | 0.1972 |
| odds_elo_poisson | 5700 | 0.9678 | 0.1972 |
| odds_elo_lr | 5700 | 0.9712 | 0.1977 |
| b365_preclosing_proportional | 5700 | 0.9603 | 0.1948 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| odds_elo_poisson_diag | odds_elo_lr | 5700 | -0.0035 [-0.0050, -0.0019] | -0.0006 [-0.0009, -0.0002] |
| odds_elo_poisson_diag | b365_preclosing_proportional | 5700 | +0.0073 [+0.0043, +0.0104] | +0.0024 [+0.0015, +0.0033] |
| odds_elo_poisson | odds_elo_lr | 5700 | -0.0034 [-0.0055, -0.0013] | -0.0005 [-0.0008, -0.0002] |
| odds_elo_poisson | b365_preclosing_proportional | 5700 | +0.0074 [+0.0042, +0.0107] | +0.0024 [+0.0015, +0.0034] |
| odds_elo_poisson_diag | odds_elo_poisson | 5700 | -0.0001 [-0.0017, +0.0015] | -0.0000 [-0.0002, +0.0001] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- odds_elo_poisson_diag: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- odds_elo_poisson: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
