# b2-06-learners: Do TabPFN v2 or TabM beat the production GBDT ensemble on the same 61 features? (retrospective)

Generated 2026-10-27T18:30:39.071474+00:00 by `python -m experiments.b2_harness b2-06-learners --stage retrospective`. Registered 2026-10-27 in commit `8d51cfeca3`.

**Hypothesis.** TabPFN reports state-of-the-art results on small tabular data from a single forward pass (grade B, arXiv 2605.13986, 2609.17895) and TabM is the strongest trained tabular deep model (grade B, arXiv 2410.24210). On the production 61 pre-lineup features a better learner could lower log loss, but docs/domain_knowledge.md section 8 expects little: the production ensemble already ties a one-feature Elo logit, so the gap is information rather than learner capacity.

**Decision rule.** Primary: pooled development log-loss difference of each candidate minus gbdt_ensemble. A candidate wins if its paired 95% CI lies entirely below zero and its warm refit-plus-forecast takes under 10 minutes within 8 GB of GPU memory; if both win, the one with the lower pooled log loss is chosen. The winner becomes the candidate learner for a separate pre-registered production comparison; production is not changed by this experiment. If no candidate wins, the GBDT ensemble stays. Secondary (descriptive): each learner minus odds_elo_lr (the b2-03 default one-covariate model), each minus b365_preclosing_proportional, RPS, and argmax accuracy computed from the per-match forecasts (accuracy never decides; project evaluation standard). TabPFN v3.5 is registered separately (b2-06b) with this exact setup once the Prior Labs licence login is done. The 2025/26 retrospective is descriptive only.

Lower is better. Pooled over the stage's seasons; n differs where odds are missing.

| Forecaster | n | Log loss | RPS |
|---|---:|---:|---:|
| tabpfn_v2 | 380 | 1.0437 | 0.2138 |
| tabm | 380 | 1.0316 | 0.2097 |
| gbdt_ensemble | 380 | 1.0417 | 0.2125 |
| odds_elo_lr | 380 | 1.0240 | 0.2086 |
| b365_preclosing_proportional | 380 | 1.0185 | 0.2057 |

Paired differences (model minus reference; negative favours the model), 2,000 calendar-week block bootstrap resamples, unadjusted 95% intervals.

| Model | Reference | n | Log-loss diff [95% CI] | RPS diff [95% CI] |
|---|---|---:|---|---|
| tabpfn_v2 | gbdt_ensemble | 380 | +0.0020 [-0.0116, +0.0156] | +0.0012 [-0.0033, +0.0058] |
| tabpfn_v2 | odds_elo_lr | 380 | +0.0196 [-0.0049, +0.0419] | +0.0052 [-0.0016, +0.0113] |
| tabpfn_v2 | b365_preclosing_proportional | 380 | +0.0251 [+0.0051, +0.0420] | +0.0080 [+0.0018, +0.0135] |
| tabm | gbdt_ensemble | 380 | -0.0101 [-0.0217, +0.0015] | -0.0028 [-0.0065, +0.0007] |
| tabm | odds_elo_lr | 380 | +0.0075 [-0.0172, +0.0298] | +0.0012 [-0.0063, +0.0082] |
| tabm | b365_preclosing_proportional | 380 | +0.0130 [-0.0084, +0.0323] | +0.0040 [-0.0034, +0.0105] |
| gbdt_ensemble | odds_elo_lr | 380 | +0.0177 [-0.0050, +0.0381] | +0.0039 [-0.0024, +0.0102] |
| gbdt_ensemble | b365_preclosing_proportional | 380 | +0.0232 [+0.0048, +0.0397] | +0.0068 [+0.0010, +0.0121] |

Per-season scores, full-precision values and provenance hashes are in the JSON file next to this report; per-match forecasts are in `data/phase_b/b2/` (gitignored).
