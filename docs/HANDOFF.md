# Handoff: 18 October 2026

The current user priority is a fan-first data explorer centred on team/player
comparisons, with advanced options and FPL profiles/photo references. Its first
usable delivery is implemented; see [the expansion plan](data_explorer_plan.md)
for delivered scope and the remaining work. FotMob ingestion remains a separate
later task, to start only when the user asks.

## Explorer delivery

- Read-only `/api/explorer` options/query endpoints use a versioned cache of
  8,040 unique matches and 68,517 eligible player observations. Coverage follows
  the current selection; match, xG and player coverage are separate.
- Teams/Players comparisons include bars, date-spaced observed-total trends,
  goals-versus-xG scatter, player profiles and observed appearance rows. Filters
  cover season, club, name search, role, date, venue and minimum minutes, with
  player totals/per90, pagination, full-filter CSV and restored URL state.
- xGChain/xGBuildup use stable player/match joins from raw Understat logs.
  Accepted FPL links supply photo references, current club/position/status code,
  news and fantasy price, clearly separated from historical appearances. Initials
  handle missing photos. A Haaland portrait loaded during browser verification.
- Arbitrary tactical profiles and misleading proxy units have left the explorer
  UI. The retired tactical-profile endpoint returns HTTP 410. Legacy feature
  queries count before pagination. The Euro freeze-frame demo is separate.
- League rankings use filtered team aggregates sorted by the requested metric.
  Season coverage counts results, xG and eligible player observations. Advanced
  uses `/api/explorer/analysis` for six registered calculated pre-match metrics,
  configurable axes/ranges, full matched scatter, histogram, quartile box/summary,
  exact rows and matching CSV export.
- Richer FPL statistics mode and flexible multi-provider datasets remain optional
  future work. Broader multi-season and metric-specific coverage ambitions in the
  plan should not be mistaken for delivered controls. No ingestion was run for
  this explorer delivery; the source snapshot below is unchanged.

Nine source-backed explorer tests, TypeScript checks and the final Vite build pass.
The suite includes population agreement for missing y-axis values; it completed in
9.09 seconds with three nonblocking warnings. Desktop and a
390-pixel mobile viewport have been checked, including Advanced without page
overflow. Browser checks confirmed all 380 feature rows for 2025/26, plus histogram,
quartiles and coverage matrix rendering.
The normal backend needs a restart to load the new routes. QA used
frontend port 5174 and backend port 8001 with model startup disabled; an offline
prediction-model indicator is expected in that QA session.

## Existing operational handoff

Continue in `C:\Users\hp\Documents\Projects\football_pred`, on
`codex/live-evaluation`. The latest implementation commit is `b3c92cf`;
player recovery commits are `4ded2c3` and `5ae5879`. These changes have not been
merged into `main` or pushed during this work. Continue the existing checkout.

Read `AGENTS.md` and `CLAUDE.md`, then run the mandatory projectmem startup tools.
The editable working plan is [`.projectmem/plan.md`](../.projectmem/plan.md).
Some older project-map counts and reports describe earlier snapshots; use the
timestamped records below for this handoff and recheck live state before acting.

## Completed work

- Phase A integrity and evaluation audit, including current processed-game player
  coverage and the constant-feature guard. Provider gaps remain explicit.
- Phase B historical backfill and baseline research. The selected xG Poisson
  retrospective log loss was 1.0349, versus 1.0402 for the production ensemble and
  1.0185 for Bet365 pre-closing. The paired comparison did not establish a reliable
  improvement. No replacement match model was promoted. See
  [Phase B findings](phase_b_findings.md); research completion does not mean all
  production-hardening work is complete.
- Separate player projections restored using observed history, without fabricated
  shots on target. Predictions are conditional on the player appearing; they do
  not model selection, injuries or confirmed lineups. The saved evaluated weights
  were fitted through 19 May 2024, without an after-evaluation refit.
- Player pitch/table rendering, history dates, source freshness, and Mins, Impact
  and Goal involvement tooltips. Copy was revised with the humanizer skill.
- Coverage now reloads and hash-validates the live snapshot, rather than reporting
  stale raw-cache counts. Completed ingestion responses include completed run
  metadata. A corrupt snapshot yields unverified coverage.

The impact target is `minutes/90 + 4*goals + 3*assists + 0.2*shots + 0.5*key_passes`.
The model predicts that custom index from past observations. It is not an official
fantasy score or provider rating. See [player recovery](player_projection_recovery.md)
for the exact input contract, validation, minutes baseline and limitations.

## Last verified live state

These are snapshot facts, not a claim about the time this file is read. The normal
ingestion check captured sources at about 15:38 UTC on 18 October; API startup
captured a further snapshot at about 15:39 UTC (21:09 IST) with the same counts.

| Item | Last verified value |
|---|---|
| Processed current-season results | 60, latest result date 12 October 2026 |
| Football-Data current-season results | 60 |
| Live Understat completed results with xG | 68, latest result date 18 October |
| Source results absent from processed data | 8 |
| FPL state for those eight results | Provisional completion true; final completion false |
| Raw player-log cache | 65 completed games; 68,671 player observations in all seasons |
| Eligible player feature rows | 68,517 |
| Quarantined rows | 154 across five older games lacking required match metadata |
| Original prospective forecasts | 4, all preserved |
| Settled forecasts | 0; performance metrics remain null |

The five older missing games are Brentford-Liverpool, Everton-Chelsea,
Fulham-Hull, Manchester City-Ipswich and Newcastle-Aston Villa. The three newer
source results are Brighton-Crystal Palace, Bournemouth-Sunderland and
Leeds-Manchester United. Those three have provisional results but no downloaded
player rows in the checked cache. Nottingham Forest-Arsenal had no completed
result in the last snapshot. Recheck all of this before describing present status.

An ingestion run today does not imply that the latest processed match date is
today. The UI now separates run time, source capture time and processed result date.
The CLI returns nonzero when required processed coverage is incomplete; inspect
the report to distinguish a provider gap from an execution failure.

## Next work

1. Inspect existing services and local reports, then run a normal ingestion check:
   `.venv\Scripts\python.exe -m src.data_collection.update_pipeline`.
2. Reconcile newly available source data. Merge missing games into the processed
   dataset only when required real match metadata and statistics are available.
   Do not fill missing measurements with invented values.
3. Score the existing four forecasts only when the registered settlement rule is
   met. If sources remain provisional or incomplete, report the exact blocker.

Settlement requires matching Football-Data/Understat results or matching final
FPL `finished=true`/Understat results. `finished_provisional=true` alone is
insufficient. Preserve first forecasts, their capture times and archived sources.

The registered protocol ID is
`d64b067bbb99d0c8ac38cea3962f6403a676baf12368aaf30531b69cacc5d4a8`, recorded in
[`experiments/live_evaluation_registration.json`](../experiments/live_evaluation_registration.json).
The registered bytes of these files were verified unchanged at the last check:

- `src/models/phase_b_models.py`
- `src/pipeline/live_evaluation.py`
- `src/data_collection/live_sources.py`

Do not casually edit these pinned files or rewrite forecasts after outcomes arrive.
Any protocol change needs explicit version review. Interim metrics are descriptive;
primary analysis is after 2026/27. Do not tune or promote a model from this tiny sample.

Later work remains: review/retrain or retire legacy MatchMLP components, remove
custom-fixture matchweek/weather placeholders, and implement scheduled ingestion.
Legacy PlayerMLP remains for compatibility but is not the restored player inference
path. Tactical data, broader production hardening and later roadmap phases are
still pending. Frontend status polling every 30 seconds only reads status.

## Local evidence and verification

Inspect `data/processed/source_reconciliation.json`, `data/processed/data_quality.json`,
ingestion status metadata, and `data/live_evaluation/latest_report.json`. The frozen
protocol, `forecasts.sqlite`, source snapshots, integrity audit and pre-refresh
archive are under `data/live_evaluation/`. Data is gitignored; preserve these local
artifacts and do not commit or silently regenerate the forecast ledger.

The final targeted suite passed 63 unique tests. The 19 ingestion tests passed again
after the final run-metadata fix. TypeScript checks and the Vite build passed.
The in-app browser checked the desktop UI and a 390 by 844 mobile viewport,
including keyboard focus, Escape and tooltip bounds. Physical touch was not tested.
See [the recovery report](player_projection_recovery.md) for validation details.

QA services may still occupy `127.0.0.1:8000` and `127.0.0.1:5173`; check before
starting duplicates. The QA backend was started without reload. If Node is absent
from the shell, the bundled executable used was
`C:/Users/hp/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe`.
Leave the existing local `.mcp.json` and generated projectmem summary changes alone.

The user requires verified facts and figures, and welcomes questions where a real
decision is needed. Keep UI explanations plain, accurate and consistent with the
implemented calculations. Historical reports retain their dated experimental results.
