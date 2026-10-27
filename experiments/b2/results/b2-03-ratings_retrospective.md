# b2-03-ratings: Rating upgrades: pi-ratings and odds-derived Elo versus the result Elo (retrospective)

Generated 2026-10-27T17:32:59.559286+00:00 by `python -m experiments.b2_harness b2-03-ratings --stage retrospective`. Registered 2026-10-27 in commit `80a734da4e`.

**Hypothesis.** Pi-ratings (Constantinou & Fenton 2013, grade B: 'outperform considerably' Elo variants) and Elo updated from past pre-match odds (Wunderlich & Memmert 2018, grade A: odds-Elo beats goal- and result-based Elo) forecast better than the Phase B goal-margin Elo as one-covariate logits. Inside the market-anchored stack none of them is expected to add information, since b2-02 found the Elo adds none.

**Decision rule.** Two primary comparisons (unadjusted 95% CIs, multiplicity acknowledged): pi_lr minus elo_lr and odds_elo_lr minus elo_lr, pooled development log loss. A rating whose CI lies entirely below zero replaces the Elo as the default rating covariate for later B2 experiments (preseason priors, learner swap); if both qualify, the one with lower pooled log loss is the default. If neither qualifies, the Elo stays the default. Secondary: each anchored_b365_* minus b365_preclosing_proportional; a CI entirely below zero would mean that rating adds information to pre-closing odds. Production is not changed by this experiment. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| pi_lr | 380 | 1.0328 | 0.2114 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| anchored_b365_pi_lr | 380 | 1.0196 | 0.2061 |
| anchored_b365_odds_elo_lr | 380 | 1.0193 | 0.2060 |
| anchored_b365_elo_lr | 380 | 1.0191 | 0.2059 |
| elo_lr | 380 | 1.0278 | 0.2096 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| pi_lr | elo_lr | 380 | +0.0050 [-0.0073, +0.0180] | +0.0017 [-0.0023, +0.0061] |
| pi_lr | b365_preclosing_proportional | 380 | +0.0143 [+0.0001, +0.0291] | +0.0056 [+0.0009, +0.0101] |
| odds_elo_lr | elo_lr | 380 | -0.0038 [-0.0168, +0.0095] | -0.0011 [-0.0054, +0.0031] |
| odds_elo_lr | b365_preclosing_proportional | 380 | +0.0055 [-0.0062, +0.0176] | +0.0028 [-0.0007, +0.0062] |
| anchored_b365_pi_lr | elo_lr | 380 | -0.0082 [-0.0234, +0.0065] | -0.0036 [-0.0084, +0.0014] |
| anchored_b365_pi_lr | b365_preclosing_proportional | 380 | +0.0011 [-0.0006, +0.0028] | +0.0003 [-0.0002, +0.0009] |
| anchored_b365_odds_elo_lr | elo_lr | 380 | -0.0085 [-0.0238, +0.0062] | -0.0036 [-0.0085, +0.0013] |
| anchored_b365_odds_elo_lr | b365_preclosing_proportional | 380 | +0.0008 [-0.0007, +0.0022] | +0.0003 [-0.0002, +0.0007] |
| anchored_b365_elo_lr | elo_lr | 380 | -0.0087 [-0.0238, +0.0057] | -0.0037 [-0.0084, +0.0011] |
| anchored_b365_elo_lr | b365_preclosing_proportional | 380 | +0.0006 [-0.0005, +0.0017] | +0.0002 [-0.0001, +0.0005] |
| pi_lr | odds_elo_lr | 380 | +0.0088 [-0.0024, +0.0198] | +0.0028 [-0.0009, +0.0065] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
