# Player projections and freshness recovery — 18 October 2026

Player projections are restored through a separate sourced model, while the
production match ensemble and registered prospective xG-Poisson experiment remain
unchanged. The legacy PlayerMLP is not used for these player predictions.

## What the player numbers mean

The observations contain appearances, not full squad nonappearances. Every
projection is **conditional on the player appearing**. Neither the displayed eleven
nor minutes estimates predict selection, injury absence or a confirmed lineup.
Players without matched observations in the preceding 200 days are omitted.
Current candidates come from open FPL-linked squad spells; historical candidates
come only from earlier club appearances. Historical player predictions use earlier
calendar dates, never the requested match's actual participants or outcomes.

The contribution index is a declared engineered target:

`minutes / 90 + 4 * goals + 3 * assists + 0.2 * shots + 0.5 * key_passes`

It is not FPL points, a provider rating, or a measurement. The API's new
`projected_impact_score` exposes this estimate. `projected_fantasy_score` remains
as a compatibility alias with the same value; consumers should migrate to the new
field. `history_as_of` records each player's latest eligible observation.

The nine inputs are prior-five-appearance means of minutes, starts, goals,
assists, xG, xA, shots and key passes, plus minutes in the last appearance. No
shots-on-target proxy, missing cards, invented demographics, or inferred set-piece
duties enter the model. The same history computation is checked at training and
inference. First appearances have no prior history and are excluded from training.

## Measured chronological comparison

Train: 2020/21–2023/24, 42,531 eligible rows. Validation: 2024/25, 11,415 rows.
Retrospective evaluation: 2025/26, 11,343 rows. Settings were fixed for this run;
model-versus-baseline selection used validation only. The exact evaluated weights,
fitted through 19 May 2024, are persisted without a later refit.

| Task | Selected approach | Validation | 2025/26 retrospective | Rolling baseline on 2025/26 |
|---|---|---:|---:|---:|
| Contribution index, MAE | LightGBM | 1.2184 | 1.1632 | 1.1931 |
| Minutes if appearing, MAE | Prior-five mean | 18.3997 | 19.1775 | 19.1775 |
| Goal involvement if appearing, Brier | LightGBM | 0.1112 | 0.1063 | 0.1251 |

The minutes candidate had validation MAE 19.5994, so it was not selected. Lower
is better for all metrics above. These are appearance-row errors, not lineup
selection scores. No statistical significance or fresh prospective improvement is
claimed; 2025/26 has previously been inspected.

Reproduction: `python -m src.models.player_projection`. The artifact is
`models/player_projection.joblib`; full-precision metrics, input-file hashes,
artifact hash and limitations are in `models/player_projection_report.json`.

## Five-result investigation

Fresh source capture at 2026-10-18 12:36 UTC, corroborated by the subsequent local
startup capture at 12:45 UTC, still contains 60 Football-Data results and 65
Understat results. FPL marks the five extra Understat results **provisionally
finished** (`finished_provisional=true`) while its final `finished` flag remains
false; scores are populated. The registered experiment accepts the final flag or
Football-Data confirmation. This is a final-confirmation gap, not an assertion
that the matches have not been played. The processed feature pipeline also still
requires their Football-Data match coverage; no team statistics are invented.

The affected match IDs are `2026_BRE_VS_LIV`, `2026_EVE_VS_CHE`,
`2026_FUL_VS_HUL`, `2026_MCI_VS_IPS`, and `2026_NCA_VS_AVL` (17 October).
They remain outside processed matches and feature generation. The related 154
player rows remain quarantined. This source gap is still unresolved; no result
date was forced forward and no missing team statistics were filled.

Evidence: hash-verified snapshots under `data/live_evaluation/snapshots/`, with the
latest audit in `data/processed/source_reconciliation.json`. Normal live
ingestion updates that audit. The registered live source/evaluator bytes are
unchanged; the experiment's first forecasts remain immutable.

## Freshness display

The API coverage response now includes `last_ingestion` loaded from
`data/processed/ingestion_status.json`. Coverage's `checked_at_utc` describes a
local coverage calculation; it is not treated as the last remote ingestion time.
Each ingestion records actual start/completion time, status and errors, including
failures. Startup reports `SOURCE_GAP` when its verified cache still has incomplete
coverage, and prints a final check time separately from the latest result date.

The dashboard shows the ingestion time in the viewer's local timezone, latest
processed result date, processed-match count and coverage gaps. “Refresh status”
reads status; it does not launch ingestion. A 30-second status poll picks up the
backend's background completion. In the verified run, the check is today while
the latest processed result remains **12 October 2026** and coverage is incomplete.

## Verification

- Saved-artifact regression reproduces all reported retrospective metrics.
- Chronology and counterfactual checks prevent own-match inputs and future rows.
- 63 unique targeted tests pass across player, live-evaluation, inference, fixture,
  ingestion and feature-integrity suites.
- TypeScript and the Vite production build pass; design detector reports no findings.
- In-app browser verified at desktop size and a 390-pixel mobile viewport: pitch
  populated, final tooltip copy visible, keyboard focus and Escape work, tooltips
  stay inside the viewport, and the page has no horizontal overflow. This is
  browser viewport testing, not a physical-device touch test.
- Existing frontend lint warnings and Windows/joblib warnings remain nonblocking.

## Coverage correction and settlement recheck, 18 October evening

Issue #0024 is fixed. Coverage now reloads the hash-verified live snapshot rather
than counting only the older production Understat cache. The snapshot's IDs are
compared against actual processed match IDs; a damaged snapshot yields an
unverified status instead of silently falling back to a stale complete report.
The API and ingestion summary use the same coverage after capture. Returned
ingestion JSON also includes the completed run state, rather than its earlier
running state (#0025).

The source snapshot captured at 15:38 UTC (21:08 IST) contains 68 Understat results
and 60 Football-Data results. Eight sourced results are outside the processed
dataset, and all eight have FPL provisional completion with the final completion
flag still false. The dashboard shows these counts, capture time, and the latest
source result date (18 October), separately from the processed date (12 October).

At that check, Brighton–Crystal Palace, Bournemouth–Sunderland, and Leeds–Manchester
United have provisional full-time results. Nottingham Forest–Arsenal has no
completed result in the snapshot. All four original forecasts remain unscored;
the final-confirmation rule and registered source/evaluator/model hashes have not
changed. No scores, probabilities or metrics were filled in to force settlement.

The tooltips for minutes, impact and goal involvement work in both player tables.
Their text and the longer player/freshness explanations were edited with the
Humanizer skill while preserving the calculation and appearance-only limits.
