# Live coverage and prospective evaluation

Status checked on 18 October 2026, with the latest API snapshot at approximately
21:09 IST (15:39 UTC). These counts describe that snapshot; recheck them before
reporting current coverage. The live-data refresh and prospective evaluation path
are implemented on `codex/live-evaluation`. No replacement match model was promoted.
See [the handoff](HANDOFF.md) and [player projection recovery](player_projection_recovery.md).

## Current status

| Item | Verified state |
|---|---|
| Processed 2026/27 results | 60, through 12 October |
| Completed results in the verified live Understat snapshot | 68, through 18 October |
| Completed games in the raw player-log cache | 65; separate from live result coverage |
| New validated player rows | 2,007 |
| Total observed player-match rows | 68,671 |
| Player rows eligible for processed feature generation | 68,517 |
| Rows quarantined for unavailable Football-Data match metadata | 154, from five games |
| Missing player batches/xG for the 60 processed games | 0 |
| Constant match-model features by season | None; the former strict xfail is now an ordinary passing guard |
| Registered prospective forecasts | 4 |
| Settled prospective forecasts | 0; performance metrics are unavailable |

Football-Data and processed data are eight results behind the verified Understat
snapshot. At this check, all eight had provisional FPL completion flags, without
final completion confirmation. Player rows from five older unmatched games remain
in `data/processed/player_features_quarantine.csv`; the three newer result entries
do not imply downloaded player logs. Unmatched rows are excluded from legacy
feature/training tables until actual match metadata is available. The
data-completeness flag remains false.

The standalone team-xG pilot can use Understat-only past results after checking their
identity and date against official FPL fixtures. Their result source is explicit.
Settlement requires matching Football-Data/Understat results or matching finished
FPL/Understat results; a single delayed status flag does not become a fabricated result.

## First registered fixtures

The first forecasts were captured at approximately 15:09 IST on 18 October, before
these sourced kickoffs. No already-played fixture is counted as a prospective test.

| Fixture | Kickoff, IST on 18 October |
|---|---|
| Bournemouth vs Sunderland | 18:30 |
| Brighton vs Crystal Palace | 18:30 |
| Leeds vs Manchester United | 18:30 |
| Nottingham Forest vs Arsenal | 21:00 |

Exact UTC capture/kickoff timestamps, probabilities and provenance are in
`data/live_evaluation/forecasts.sqlite`. A subsequent normal ingestion check retained
the original four records, added no duplicates, and reported zero settled forecasts.
At the evening check, Brighton, Bournemouth and Leeds had provisional results;
Nottingham Forest vs Arsenal had no completed result in the snapshot. Provisional
scores alone do not meet the registered settlement rule.

## Fixed evaluation contract

- Model: the Phase B development-selected opponent-adjusted xG Poisson model,
  with decay xi=0.008/day. Settings are read from the frozen Phase B results.
- Each fit uses observed matches on strictly earlier calendar dates, within the
  previous 1,095 days. Today's results cannot enter today's forecasts.
- Only source-verified fixtures starting within the next 24 hours are eligible.
  Source snapshots must have been captured within the preceding 15 minutes.
- The first forecast for each protocol/fixture is retained. SQLite rejects updates
  and deletions; reruns cannot replace a forecast after seeing an outcome.
- Protocol, model/source code, historical data, raw snapshots and fitted states are
  hash-pinned. Changed provenance blocks scoring. A rescheduled kickoff excludes
  the old forecast rather than silently moving its timestamp.
- Actual Bet365 upcoming odds are stored only when available and matched to the
  fixture date. Missing odds stay missing. Comparisons use identical covered matches.
- Interim metrics are descriptive. Primary analysis is after the 2026/27 season;
  no tuning or automatic model promotion uses these interim outcomes.

The registered protocol is copied to
[`experiments/live_evaluation_registration.json`](../experiments/live_evaluation_registration.json).
Do not edit hash-pinned forecasting code midstream without explicit protocol-version
review; preserve existing first forecasts and their source versions.

## Source integrity fixes

The refresh exposed and fixed issues beyond the originally missing player logs:

- The delta checker ignored the remote modification header. It now checks HTTP
  validators tied to the exact cached-file hash; an unverifiable source is not current.
- Player batches with missing identity/statistics, invalid minutes, duplicates or
  incorrect team counts are rejected before staging/merging.
- Refreshes replace upcoming Understat placeholders with completed observations.
- Missing shots on target were stored as `int(shots * 0.4)`. Observed SOT now stays
  missing; the separately named shot-activity proxy is explicitly flagged inside
  the legacy derived performance index. It is not an observed fantasy score.
- That index and every other shared historical numeric player feature, except the
  intentionally removed inferred SOT feature, were verified unchanged for all
  66,664 previously stored player rows.
- Legacy PlayerMLP predictions remain withheld because required observed SOT history
  is unavailable. A separate validated player projector now supplies the API and UI
  using observed history without SOT. Its minutes, impact and goal-involvement
  estimates are conditional on an appearance, with history dates and explanatory
  tooltips. See [its feature contract and validation](player_projection_recovery.md).
- Missing match metadata previously assigned live player rows to September 2020.
  That leakage path is removed: unmatched rows are quarantined, and source date/season
  joins and historical split counts are now tested directly.
- The legacy upcoming-card endpoint no longer invents a slate, replays finished
  games, or exposes unsourced cached what-if cards as real upcoming fixtures.
- Fixture-pipeline tests now store hypothetical test cards in temporary directories.

The pre-refresh data is preserved under
`data/live_evaluation/pre_refresh_20261018/`. Production match-model artifact hashes are
unchanged. Existing model/feature assumptions are not a claim of complete production
readiness; no injury-aware or confirmed-lineup claim is made for this pilot.

## Run and inspect

Each normal ingestion invocation, including the existing API startup check, also
captures eligible forecasts and scores eligible settled records:

```powershell
python -m src.data_collection.update_pipeline
```

The CLI prints the complete result and exits with a nonzero status when required processed
coverage is incomplete or verification fails. The eight-result provider gap at the
last check causes that incomplete status even though the isolated prospective ledger works.
API startup runs ingestion; frontend polling only reads status. No periodic ingestion
scheduler has been added.

Run the experiment separately, inspect coverage, or skip the experiment for a data-only check:

```powershell
python -m src.pipeline.live_evaluation
python -m src.data_collection.data_quality
python -m src.data_collection.update_pipeline --no-live-evaluation
```

`--snapshot PATH --score-only` supports offline inspection of an archived snapshot.
It cannot manufacture outcomes that the snapshot did not contain. Current status
is also available through `/api/data/coverage` and the `data_quality` field in `/api/health`.

Artifacts under gitignored `data/live_evaluation/` include `protocol.json`, the ledger,
timestamped source snapshots, `latest_report.json`, and `verified_pipeline_run.json`.
No dataset, invented fixture, test card or outcome is committed as live source data.
Coverage reporting reloads and hash-validates the referenced live snapshot. A bad
snapshot is reported as unverified. `data/processed/source_reconciliation.json`,
`data/processed/data_quality.json` and ingestion run metadata separate the processed
result date from the source capture and run completion times.

## Verification

The initial targeted regression suite passed **65 tests**, covering ingestion validation,
ledger timing/immutability/provenance, source coverage, constant features, historical
split boundaries, leakage, model inference and isolated fixture persistence:

```powershell
python -m pytest tests/test_live_data.py tests/test_live_evaluation.py tests/test_feature_constancy.py tests/test_phase_b.py tests/test_models.py tests/test_feature_leakage.py tests/test_inference.py tests/test_fixture_pipeline.py -q
```

Windows sandbox runs may need a new workspace-local `--basetemp` directory. Existing
joblib/core-count warnings did not affect the passing runs. Source download/cache
verification and real repeated-capture checks were run separately.

After player recovery and coverage fixes, a separate targeted run passed **63 tests**:

```powershell
python -m pytest tests/test_live_data.py tests/test_live_evaluation.py tests/test_player_projection.py tests/test_inference.py tests/test_fixture_pipeline.py tests/test_models.py tests/test_expected_xi.py tests/test_feature_leakage.py tests/test_feature_constancy.py -q --tb=short
```

The 19 ingestion tests were rerun successfully after the final run-metadata fix;
this is a subset rerun, not 19 additional unique tests. TypeScript checks and the
Vite build passed. The in-app browser verified player rendering, freshness copy,
keyboard tooltips and a 390 by 844 mobile viewport. A physical touch device was
not tested. Details are in [player projection recovery](player_projection_recovery.md).
