# Handoff: 27 October 2026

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
pre-registered b2-09), log loss 1.0217; previous production ensemble 1.0402;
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
