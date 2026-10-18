# Phase B findings — 18 October 2026

The historical backfill and baseline experiments are complete. They do not establish
a reliable replacement for the production ensemble or an advantage over the market.
Production match artifacts and the canonical Phase A benchmark remain unchanged.
For subsequent player-model work and live source coverage, see [the current handoff](HANDOFF.md).

## What was built

- Isolated backfill: `python -m src.data_collection.historical_backfill`. It validates
  7,980 real EPL fixtures from 2005/06 through 2025/26, complete Bet365 pre-closing
  odds, exact team identities, unique fixtures, dates, score labels and season sizes.
- Historical team xG: 4,534 accepted Understat match pairs from 2014/15 onward.
  All 26 date-disputed pairs (13 in each of 2015/16 and 2016/17) are excluded from
  xG fitting. Original dates and rejected fixture IDs are retained locally.
  The underlying provider timestamp disagreement is unresolved; no dates were guessed.
- Expanding validation on 2022/23, 2023/24 and 2024/25, with settings frozen before
  scoring 2025/26. Candidates: expanded-history and 2020-start Elo logistic regression,
  independent Poisson, joint Dixon–Coles, opponent-adjusted xG Poisson, ten-feature
  proportional-odds regression, and a market-logit residual model.
- Full source hashes, configuration ledger, library versions, per-match forecasts,
  and paired calendar-week bootstrap comparisons. No observation values were imputed.
  Elo initialization and zero-centered cold-start strengths are explicit model priors.

## What the results support

Opponent-adjusted xG Poisson (xi=0.008/day) was selected using development validation.
On the 380-match 2025/26 retrospective check:

| Reference | Log loss |
|---|---:|
| Validation-selected xG Poisson | 1.0349 |
| Existing calibrated ensemble | 1.0402 |
| Bet365 pre-closing | 1.0185 |
| Market average closing | 1.0118 |

The selected model's log-loss difference against the ensemble is -0.0053 with a
95% calendar-week bootstrap interval of [-0.0201, +0.0108]. This does not establish
an improvement. Against market-average closing probabilities, its difference is
+0.0232 [+0.0048, +0.0416], favoring the market.

The pre-closing market residual model scores 1.0202 versus Bet365's 1.0185:
difference +0.0017 [-0.0008, +0.0043]. Its tiny development-season improvement did
not translate into evidence of an out-of-sample edge. No betting-value claim follows.

Expanded-history Elo scores 1.0278 versus 1.0304 for the 2020-start variant:
difference -0.0026 [-0.0080, +0.0029]. Both rating warm-up and classifier fitting
history change in this comparison, so it does not isolate a causal benefit of backfill.
Elo has the lowest standalone retrospective log loss, but it was not the
development-selected family; changing the winner now would use test results for selection.

The existing uncalibrated MatchOrdinalNet scores 1.1926, worse than uniform
probabilities (log(3), approximately 1.0986). The selected xG model's paired difference
against it is -0.1576 [-0.2162, -0.1011]. None of the three existing tree components
shows a detectable advantage over the selected simple model in these comparisons.
These component checks use current raw probabilities, without new individual
calibration or retraining. They do not prove that all neural/tree architectures are inferior.
Intervals are unadjusted for multiple comparisons.

## Problems encountered and verification

- Historical club aliases were incomplete. The backfill stopped until exact aliases
  were added; fuzzy guesses were never used.
- Provider dates disagree for 26 historical xG pairs. Those xG values remain excluded;
  results and odds are retained from Football-Data.
- The new Dixon–Coles optimizer initially reported success at its starting values
  after an infeasible probability step. A real-source regression reproduced a maximum
  gradient of 198.5. A finite differentiable barrier and an independent projected-gradient
  guard fixed it. Development selection was rerun before retrospective evaluation.
- All 15 Phase B tests passed, including the numerical regression, analytic gradients,
  probability mass, source rejection, same-week/future-result invariance, and holdout/
  closing-odds exclusion. Ten existing model and feature-leakage tests also passed.
- Test processes emit existing joblib/core-count warnings and a Windows pyreadline
  destructor warning at shutdown; all reported test runs returned success.

## What remains

There is no production promotion in this phase. Keep the selected simple model as a
research reference and preserve the current serving model while a fresh chronological
evaluation is prepared. Any NN-free ensemble comparison must be selected using only
pre-2025/26 folds, not by adjusting weights against this report's retrospective scores.

The 2025/26 season was already inspected in earlier audits and is not a fresh
confirmatory holdout. Further selection should not reuse it. Fresh evaluation also
needs a reliable source and coverage checks for 2026/27 xG/player data; this historical
backfill does not fix open player-data issue #0005 or supply injury history.

The next production work remains versioned model/feature metadata, coverage and
drift monitoring, removal of unsourced custom-fixture defaults, and retraining or
retirement of legacy MLP checkpoints. No SoccerNet/video work is included here.

## Reproduce and inspect

Detailed metrics and the evaluation contract: [phase_b_results.md](phase_b_results.md).
Machine-readable results: [phase_b_results.json](../experiments/phase_b_results.json).

Use the existing Phase A data setup first: [DATA_SETUP.md](DATA_SETUP.md). Then run:

```powershell
python -m src.data_collection.historical_backfill
python -m experiments.run_phase_b --stage validation
python -m experiments.run_phase_b --stage evaluate
python -m pytest tests/test_phase_b.py tests/test_models.py tests/test_feature_leakage.py -q
```

The source downloads, manifests, rejected IDs, intermediate features and per-match
forecasts live under gitignored `data/phase_b/`. Offline revalidation is available with
`python -m src.data_collection.historical_backfill --offline`.
