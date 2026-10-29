# Handoff history

Earlier handoffs, newest first, kept for the record. The current handoff is [`../HANDOFF.md`](../HANDOFF.md); where these conflict with it, it wins. Paths that moved to this archive folder on 29 Oct 2026 are not rewritten here.

# Handoff: 29 October 2026 (morning)

Start here in a new chat. Read `AGENTS.md` and `CLAUDE.md`, then run the projectmem
startup trio (`get_instructions`, `get_summary`, `get_project_map`). If the projectmem
MCP server is not connected, use the CLI instead: `pjm show`, `pjm map`, `pjm plan`,
and `pjm log/attempt/fix/decision/note` for writes. The 27 October handoff is kept
below for history; where it conflicts with this section, this section wins.

## Where things are

- Branch `phase-b2` (local only, no upstream), 6 commits ahead of `origin/main`:
  the b2-13 and b2-13b autoencoder experiments (both negative, production unchanged).
- **Uncommitted work from 28-29 October** (code and docs only, no data files):
  `.gitattributes` (#0039), `src/api/explorer.py` and `tests/test_explorer.py`
  (#0037), `src/pipeline/fixture_pipeline.py` and `tests/test_fixture_pipeline.py`
  (kickoff times), the frontend redesign under `frontend/` (#0038; Recharts added to
  `package.json`), `DESIGN.md`, `PRODUCT.md`, this file, and `.projectmem/` (map,
  plan, issues 0037-0039). The user has not yet asked for a commit. Proposed split,
  keeping code/test, docs and data commits separate:
  1. `fix: pin line endings of the protocol-hashed files (#0039)`: `.gitattributes`
  2. `feat: expose match statistics, odds, squad values and more features in the explorer API`:
     `src/api/explorer.py`, `src/pipeline/fixture_pipeline.py`, both test files
  3. `feat: landing page, rebuilt data explorer and boot animation`: `frontend/`
  4. `docs: handoff, product and design notes for the redesign`: `docs/HANDOFF.md`,
     `PRODUCT.md`, `DESIGN.md`, `.projectmem/`
  Merge `phase-b2` to `main` only after the full suite passes; ask before any force-push.
- Full test suite: **232 passed** on 28 October, after the explorer changes.
  `npm run build` and `npx tsc -b` are clean; the impeccable detector reports `[]`.

## Last verified live state (ingestion of 28 October, 16:43 UTC)

Snapshot facts, not a claim about the time this file is read.

| Item | Value |
|---|---|
| Last ingestion | complete, 16:43:54 UTC, no errors |
| Current-season results (Football-Data / Understat with xG / settled) | 80 / 80 / 80, latest 2026-10-25 |
| Prospective ledger | 5 forecasts recorded, 5 settled, none pending; protocol `d64b067bbb99...` unchanged |
| Next kick-off | Chelsea v Manchester United, 2026-10-31 12:30 UTC |

**Action needed before the weekend.** Forecasts are captured only in the 24 hours
before each kick-off, and only when ingestion runs (API startup runs it, or
`.venv\Scripts\python.exe -m src.data_collection.update_pipeline`). Run it at least
once between 2026-10-30 12:30 UTC and the first kick-off, and again before later
kick-offs, or those first forecasts are lost: the ledger is first-forecast-only.

## What changed on 28-29 October

- **Production match model (28 Oct, b2-09).** The odds-Elo Poisson score matrix
  (`src/models/score_model.py`, `models/score_model.json`) replaced the GBDT/NN
  ensemble. 2025/26 holdout log loss 1.0217, against Bet365 pre-closing 1.0185
  (+0.0032 [-0.0084, +0.0142]) and the previous ensemble 1.0402. Refit only at a
  season boundary (`python -m src.models.score_model --fit`), then rerun the benchmark.
- **Shots-on-target Elo added to the production model (29 Oct, b2-16, user decision).**
  The score model now has a second covariate: an Elo moved by each match's home share
  of shots on target (k 40, home 0), from the Football-Data E0 files (HST/AST; the
  current season from `combined_football_data.csv`). Development 2010/11-2024/25:
  -0.0013 [-0.0025, -0.0001] against the odds-Elo-only model (a post-hoc Bonferroni
  97.5% interval reaches +0.0001). 2025/26 holdout 1.0201 against 1.0217 for the b2-09
  model (-0.0016 [-0.0062, +0.0028]), which stays in the benchmark as a comparison row.
  A refit is required whenever `models/score_model.json` predates this change: the
  loader refuses the old one-covariate file.
- **Experiments b2-10 to b2-13b** were all negative (match importance, no-crowd, rest,
  referee, weather, fitted player ratings, autoencoders). See
  `docs/phase_b2_findings.md` and `experiments/b2/results/`.
- **Frozen-protocol scare (#0039).** On 28 Oct ingestion ended "incomplete: Frozen
  protocol changed". Nothing had changed: git (`core.autocrlf=true`) had re-checked-out
  `phase_b_models.py`, `live_evaluation.py` and `live_sources.py` with CRLF, so their
  byte hashes no longer matched `protocol.json`. `.gitattributes` now pins each hashed
  file to the line ending it was frozen with: the three `.py` files LF,
  `experiments/phase_b_results.json` CRLF. Never change those pins or normalise line
  endings on these files.
- **Explorer API (#0037), `src/api/explorer.py`.** Every Football-Data season file
  from 2005/06 (`data/phase_b/raw` and `data/raw/football_data`; the production copy
  wins) supplies half-time score, referee, shots, shots on target, corners, fouls,
  cards and odds. Bet365 pre-closing covers every season; Bet365 closing and the market
  average start in 2019/20, because older files carry the Betbrain average, a different
  provider that is not relabelled; Pinnacle closing starts in 2012/13; O/U 2.5 uses the
  market average. Market probabilities are a proportional de-vig of Bet365 pre-closing.
  Also new: `result_market_prob` and `sort_by=upset`; team W/D/L, clean sheets, cards
  and market-expected points; player own goals, cards, role and latest club;
  `/explorer/squad-values` (Transfermarkt, dated at each club's first match of the
  season); and `/explorer/analysis` with 20 grouped features (including `odds_elo_diff`
  from `OddsEloBook`, about 6 s on the first call, then cached) plus outcome bands.
  Kept out on purpose: lineup composite scores (they contain defaults), the six spatial
  proxies, attendance (0 rows), and player-level Transfermarkt values (there is no
  verified Transfermarkt-Understat player link).
- **Upcoming slate.** `get_latest_scheduled_predictions` attaches `fixture.kickoff_utc`
  from the newest valid snapshot. A card's own `date` is the day it was generated and
  `matchweek` is still the placeholder 28, so show `kickoff_utc`.
- **Frontend (#0038).** A new Home landing view (`HomeView.tsx`); a boot splash
  (`Splash.tsx`); freshness moved into the navbar status popover and Explorer > Sources
  (`DataStatus.tsx`); URL routing with `?view=...&tab=...` and back/forward; and the
  explorer rebuilt under `frontend/src/components/explorer/` (Clubs, Players, Matches,
  Feature lab, Sources) on Recharts 3.10.1, lazy-loaded so the main bundle stays at
  92 KB gzipped. Chart and motion rules are in `DESIGN.md` (Charts, Motion).
- **Not a bug.** "JoÃ£o Pedro", seen on 28 Oct, came from piping curl into Windows
  Python, which decodes stdin as cp1252. The API and the UI both show "João Pedro".
  Inspect API text with `python -X utf8` or as raw bytes.

## Running it

- Everything: `python run.py` refreshes all data, then serves both (see README for the flags).
  It disables the API's startup ingestion, because it has just run it.
- API: `.venv\Scripts\uvicorn.exe src.api.main:app --reload` (port 8000). Startup runs
  the ingestion delta check; set `TEAMSHEET_SKIP_STARTUP_INGESTION=1` to skip it.
- Frontend: `cd frontend; npm run dev` (port 5173, proxies `/api`).
- Browser checks use browser-harness in the user's Chrome. If charts show axes but no
  marks, the Chrome window is minimised (the page is `hidden` and requestAnimationFrame
  is throttled): call `Browser.setWindowBounds` with `normal`, then `maximized`.

## Next work

1. Commit the uncommitted work (split above) once the user agrees, then merge
   `phase-b2` to `main` after a full suite run.
2. Keep the prospective evaluation running (see the action above); settle only on
   confirmed results.
3. Season-boundary refit of the score model and a benchmark rerun (summer 2027).
4. Optional: a Transfermarkt-Understat player crosswalk (same acceptance rules as
   `src/preprocessing/player_crosswalk.py`) before showing player market values;
   replace the predictor's placeholder matchweek; review or retire the legacy MatchMLP.

---

# Earlier handoff: 27 October 2026 (superseded where it conflicts)

The 18 October backlog (missing results, unsettled forecasts) is closed. Today's
work was a research pass that sets the direction for the next modelling phase.
Read [the domain knowledge review](domain_knowledge.md) before any modelling
work. It grades every claim by evidence (A/B/C), lists its sources and maps them
to the experiments in [`.projectmem/plan.md`](../.projectmem/plan.md) under
"Phase B2".

## Where things are

Work in `C:\Users\hp\Documents\Projects\football_pred` on `main`. All work,
including the former `codex/live-evaluation` branch, is merged and pushed to
`origin/main`. Read `AGENTS.md` and `CLAUDE.md`, then run the mandatory projectmem
startup tools. Untracked `.mcp.json` and `.impeccable/review/` are local files;
leave them alone.

Full test suite: 169 passed on 27 October.

## Last verified live state

Snapshot facts, not a claim about the time this file is read. Ingestion completed
at 06:27 UTC on 27 October.

| Item | Last verified value |
|---|---|
| Football-Data current-season results | 80 |
| Live Understat completed results with xG | 80 |
| Settlement-confirmed results | 80 |
| Processed current-season results | 80, latest result date 25 October 2026 |
| Processed matches, all seasons | 2,360 |
| Player observations / eligible player feature rows | 69,125 / 69,125 |
| Quarantined player rows | 0 |
| Registered prospective forecasts | 5 recorded, 5 settled, none pending |
| Interim model metrics (n = 5) | log loss 0.7858, RPS 0.1395, accuracy 80% |
| Interim captured-market metrics (n = 5) | log loss 0.7038, RPS 0.1132, accuracy 80% |

Five forecasts are descriptive only. Primary analysis is after 2026/27; do not
tune or promote a model from them.

## What changed on 27 October

- **Ingestion fix (#0030).** soccerdata's cached Understat league list
  (`~/soccerdata/data/Understat/leagues.json`) dated from 11 August and did not
  know 2026/27. The schedule came back empty, and the pipeline appended it to
  `data/raw/stats/understat_matches_raw.csv` as an all-NaN row. That turned
  `game_id` into floats (`M_14087.0`) and emptied the player-feature bridge. The
  cache was refreshed and the raw file repaired. `read_understat_schedule` in
  `src/data_collection/update_pipeline.py` now refreshes the league list once and
  otherwise fails loudly, leaving the raw file untouched. Two regression tests
  are in `tests/test_live_data.py`. It calls soccerdata's private
  `_read_leagues`; recheck after any soccerdata upgrade.
- **Stale tests (#0031).** Four fetcher tests, the retired tactical-profile
  endpoint (now asserts 410) and the upcoming-predictions contract were aligned
  with current behaviour.
- **Research.** `docs/domain_knowledge.md`. The points that drive the next phase:
  - Odds beat every rating built from results. Judge each model and feature by
    paired log loss/RPS against de-vigged closing odds on walk-forward folds.
  - `src/models/benchmark.py` removes the overround proportionally, which is
    the least accurate de-vig method on 136,876 Pinnacle closes. Switch to
    Shin/log.
  - Asian-handicap-derived probabilities are unbiased, while 1X2 odds carry a
    favourite-longshot bias (Hegarty & Whelan 2023). AH opening/closing lines
    are already in `combined_football_data.csv` (100% coverage; Pinnacle 89%).
  - Better ratings (pi-ratings, goal-difference Elo, odds-derived Elo,
    xG-composite) beat more rolling form stats. Fit them on the full 2005/06+
    history in `data/phase_b`, which production does not use yet.
  - Team and starting-XI player ratings together beat either alone, but the gain
    is small (≈0.004 natural-log units) and still trails Pinnacle's close.
  - The EPL had no home advantage in 2020/21 (no fans), inside our training window.
  - New-manager bounce and fixture congestion are mostly folklore.
  - FBref lost its Opta advanced data in January 2026.

Current model standing (2025/26 holdout): since 28 October the production match
model is the odds-Elo Poisson score model (`src/models/score_model.py`, chosen in
pre-registered b2-09), with the b2-16 shots-on-target Elo added on 29 October: log loss
1.0201; odds-Elo-only score model 1.0217; previous production ensemble 1.0402;
Elo-only logistic regression 1.0322; Phase B xG Poisson 1.0349; Bet365
pre-closing 1.0185; Pinnacle closing 0.9875 (n = 210). See
[the benchmark](benchmark_2025_2026.md), [Phase B findings](phase_b_findings.md)
and [Phase B2 findings](phase_b2_findings.md). The frozen live-evaluation
protocol (Phase B xG Poisson) is unchanged.

## User decisions (27 October)

1. Try every learner (TabPFN v3.5 and v2, TabM, the current GBDT ensemble) and
   keep the one that wins on accuracy and feasibility. TabPFN-3/3.5 weights are
   non-commercial and need a Prior Labs login and licence acceptance; v2 weights
   are Apache-2.0 with attribution. The local RTX 4060 (8 GB) with `.venv`
   torch 2.13 + CUDA can run TabPFN.
2. Add Transfermarkt squad market values. Check the site terms first and prefer
   the CC0 dataset `dcaribou/transfermarkt-datasets` over scraping.
3. Merge finished work to `main` once the full suite passes. Keep code, test,
   docs and data commits separate. Ask before any force-push.

## Next work

1. Transfermarkt: terms check and an ingestion plan. Propose before building.
2. A pre-registered walk-forward experiment harness: expanding folds on 2005/06+
   (xG from 2014/15), paired log loss/RPS with bootstrap CIs against de-vigged
   pre-closing and closing odds, settings frozen before any 2025/26 retrospective.
3. The Phase B2 experiments, in plan order: Shin/log de-vig and an AH market
   prior; a market-anchored stack; rating upgrades; preseason priors from squad
   value; fitted player ratings; a score-matrix draw model replacing
   `draw_alpha`; match importance and a 2020/21 no-crowd term; the learner swap;
   low-expectation context checks.
4. Product gap: `/api/predictions/upcoming` is always empty, because
   `get_upcoming_fixture_slate` reads only played results while the FPL snapshot
   lists scheduled fixtures with kickoff times.

Older pending work remains: review/retrain or retire the legacy MatchMLP, remove
custom-fixture matchweek/weather placeholders, and implement scheduled ingestion.
Optional explorer follow-ups are in [the explorer plan](data_explorer_plan.md).

## Live-evaluation protocol (unchanged)

The registered protocol ID is
`d64b067bbb99d0c8ac38cea3962f6403a676baf12368aaf30531b69cacc5d4a8`, recorded in
[`experiments/live_evaluation_registration.json`](../experiments/live_evaluation_registration.json).
Do not edit these pinned files or rewrite forecasts after outcomes arrive:

- `src/models/phase_b_models.py`
- `src/pipeline/live_evaluation.py`
- `src/data_collection/live_sources.py`

Settlement requires matching Football-Data/Understat results, or matching final
FPL `finished=true`/Understat results. `finished_provisional=true` alone is
insufficient. Preserve first forecasts, their capture times and archived sources.
Any protocol change needs explicit version review.

## Local evidence

`data/` is gitignored and regenerated by
`.venv\Scripts\python.exe -m src.data_collection.update_pipeline` (add `--force`
to refetch; `--no-live-evaluation` skips only the ledger step). Inspect
`data/processed/ingestion_status.json`, `data/processed/source_reconciliation.json`
and `data/live_evaluation/latest_report.json`. The protocol, `forecasts.sqlite`
and source snapshots are under `data/live_evaluation/`; never commit or silently
regenerate the forecast ledger.

## Working rules

- Verified facts and figures only; ask when a real decision is needed.
- Browser research uses the browser-harness skill in the user's Chrome. If a site
  shows a bot check, ask the user to clear it; never spoof headers or bypass it.
- Player projections predict a custom impact index conditional on appearing
  (`minutes/90 + 4*goals + 3*assists + 0.2*shots + 0.5*key_passes`), not an
  official fantasy score. See [player recovery](player_projection_recovery.md).
