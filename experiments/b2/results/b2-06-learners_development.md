# b2-06-learners: Do TabPFN v2 or TabM beat the production GBDT ensemble on the same 61 features? (development)

Generated 2026-10-27T18:26:16.355520+00:00 by `python -m experiments.b2_harness b2-06-learners --stage development`. Registered 2026-10-27 in commit `8d51cfeca3`.

**Hypothesis.** TabPFN reports state-of-the-art results on small tabular data from a single forward pass (grade B, arXiv 2605.13986, 2609.17895) and TabM is the strongest trained tabular deep model (grade B, arXiv 2410.24210). On the production 61 pre-lineup features a better learner could lower log loss, but docs/domain_knowledge.md section 8 expects little: the production ensemble already ties a one-feature Elo logit, so the gap is information rather than learner capacity.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus gbdt_ensemble. A candidate wins if its paired 95% CI lies entirely below zero and its warm refit-plus-forecast takes under 10 minutes within 8 GB of GPU memory; if both win, the one with the lower pooled log loss is chosen. The winner becomes the candidate learner for a separate pre-registered production comparison; production is not changed by this experiment. If no candidate wins, the GBDT ensemble stays. Secondary (descriptive): each learner minus odds_elo_lr (the b2-03 default one-covariate model), each minus b365_preclosing_proportional, RPS, and argmax accuracy computed from the per-match forecasts (accuracy never decides; project evaluation standard). TabPFN v3.5 is registered separately (b2-06b) with this exact setup once the Prior Labs licence login is done. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabpfn_v2 | 1520 | 0.9745 | 0.2004 |
| tabm | 1520 | 1.0022 | 0.2088 |
| gbdt_ensemble | 1520 | 0.9850 | 0.2038 |
| odds_elo_lr | 1520 | 0.9557 | 0.1956 |
| b365_preclosing_proportional | 1520 | 0.9458 | 0.1923 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabpfn_v2 | gbdt_ensemble | 1520 | -0.0104 [-0.0206, +0.0002] | -0.0033 [-0.0061, -0.0004] |
| tabpfn_v2 | odds_elo_lr | 1520 | +0.0188 [+0.0046, +0.0342] | +0.0048 [+0.0005, +0.0095] |
| tabpfn_v2 | b365_preclosing_proportional | 1520 | +0.0287 [+0.0160, +0.0424] | +0.0081 [+0.0044, +0.0122] |
| tabm | gbdt_ensemble | 1520 | +0.0172 [+0.0079, +0.0268] | +0.0051 [+0.0023, +0.0080] |
| tabm | odds_elo_lr | 1520 | +0.0465 [+0.0299, +0.0640] | +0.0132 [+0.0081, +0.0193] |
| tabm | b365_preclosing_proportional | 1520 | +0.0563 [+0.0412, +0.0721] | +0.0166 [+0.0120, +0.0218] |
| gbdt_ensemble | odds_elo_lr | 1520 | +0.0293 [+0.0146, +0.0446] | +0.0081 [+0.0036, +0.0130] |
| gbdt_ensemble | b365_preclosing_proportional | 1520 | +0.0391 [+0.0269, +0.0524] | +0.0115 [+0.0076, +0.0155] |

Leak probes (outcomes from the cutoff onward overwritten with all-home then all-away wins; earlier forecasts must not change):

- tabpfn_v2: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00
- tabm: 2024-2025 cutoff 2025-01-04, 189 forecasts, max change 0.0e+00

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
