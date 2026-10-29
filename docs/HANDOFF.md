# Handoff: 29 October 2026 (evening)

Start here in a new chat. Read `AGENTS.md` and `CLAUDE.md`, then run the projectmem startup
calls (`get_instructions`, `get_summary`, `get_project_map`, `get_plan`). If the projectmem MCP
server is not connected, use the CLI: `projectmem instructions`, `projectmem show`, `projectmem map`,
`projectmem plan`, and `projectmem log|attempt|fix|decision|note` for writes (set
`PYTHONIOENCODING=utf-8` on Windows). Older handoffs are in [`archive/handoff_history.md`](archive/handoff_history.md).

The next chat focuses on the **frontend**: making the app better and more usable. The backend
research line is closed for now (see "Model status").

## Where things are

- Branch `phase-b2`, local only (no upstream), ahead of `origin/main` by every commit since the B2
  work began (`git rev-list --count origin/main..phase-b2`). Everything is committed; `data/` is
  gitignored and must be preserved separately. Merge to `main` only after a full suite run; ask
  before any force-push.
- One command runs everything: `python run.py` (refresh every source, rebuild fixture cards, then
  serve the API on 127.0.0.1:8000 and the app on 127.0.0.1:5173). For frontend work use
  `python run.py --skip-ingest` (ready in about 30 s, no network). Flags and timings: `README.md`,
  `docs/DATA_SETUP.md`. Logs: `data/logs/run_<time>.log`.
- Tests: full suite **272 passed** on 29 Oct evening (`.venv\Scripts\python -m pytest`, about 4 min;
  set `TEAMSHEET_SKIP_STARTUP_INGESTION=1` so API tests do not hit live sources). Frontend:
  `cd frontend; npx tsc -b; npm run build`, both clean on 29 Oct.

## Model status (backend, closed for now)

- Production match model: `odds_elo_poisson_sot_elo` (`src/models/score_model.py`,
  `models/score_model.json`): Poisson score matrix on an odds-derived Elo plus a shots-on-target Elo.
  2025/26 holdout log loss 1.0201, against Bet365 pre-closing 1.0185 (`docs/benchmark_2025_2026.md`).
  Refit only at a season boundary (`python -m src.models.score_model --fit`), then rerun the benchmark.
- Experiments b2-01 to b2-20 are summarised in `docs/phase_b2_findings.md` (specs and reports in
  `experiments/b2/`). On 29 Oct, b2-17 to b2-20 tested the new FotMob data: FotMob xG and xGOT
  ratings, fixed combinations of ratings, committees of seven models, bagging, all-competition fixture
  congestion, manager tenure and an expected-XI FotMob rating. None beats production; every result
  sits within about 0.001-0.005 of it.
- Prospective evaluation (frozen protocol `d64b067bbb99...`): 5 forecasts recorded, 5 settled, none
  pending (29 Oct). Forecasts are captured only in the 24 hours before kick-off and only when ingestion
  runs. The next round starts with Chelsea v Manchester United, 2026-10-31 12:30 UTC, so run
  `python run.py --ingest-only` (or `python run.py`) between 2026-10-30 12:30 UTC and that kick-off.
  The ledger is first-forecast-only.
- On 29 Oct, Understat could not be reached (DNS timeouts), so the last ingestion ended "incomplete"
  with the live-evaluation capture blocked; processed results are complete to 2026-10-25. Rerun when
  Understat is back.

## FotMob data (new on 29 Oct)

- Source assessment, terms and every coverage figure: `docs/fotmob_source_assessment.md`. FotMob's
  terms forbid scraping; the user decided to scrape for educational use and accepts responsibility
  (projectmem decision). Page data only, never `/api/*`.
- Fetcher `src/data_collection/fotmob_fetcher.py` (8 workers; 6,161 match pages in 15 min; cached
  re-run under a minute). Tables `src/data_collection/fotmob_tables.py` -> `data/raw/fotmob/fotmob_*.csv`
  (line-ups, events, player match stats, shots, team stats, people, market values, careers,
  crosswalks, team codes). Both run inside `run.py`.
- Injury snapshot: `python -m src.data_collection.fotmob_fetcher --snapshot 3` saves upcoming match
  pages with our fetch time (forward-only injury data). Not scheduled yet: it needs the user's OK for a
  Windows scheduled task (command in `docs/fotmob_source_assessment.md`).

## Frontend map (for the next chat)

Design system and product rules: `DESIGN.md` (tokens, typography, hairline rules, kit-colour rule,
lime-ring rule, charts, motion) and `PRODUCT.md` (no placeholder or invented values). The
`impeccable` skill is installed for UI work.

| View (`?view=`) | Component | Data |
|---|---|---|
| `home` | `components/HomeView.tsx` | `/api/models/overview` (loaded in `App.tsx`), `/api/predictions/upcoming` |
| `predict` | `components/PredictorView.tsx`, `PredictionCard.tsx` | `/api/predict/custom`, `/api/teams` (loaded in `App.tsx`) |
| `fixtures` | `components/FixturesView.tsx` | `/api/fixtures`, `/api/predict/match` |
| `explorer` | `components/explorer/ExplorerView.tsx` (tabs below, lazy chunk) | `/api/explorer/*` |
| `benchmarks` | `components/BenchmarksView.tsx` | `/api/models/overview` |

Explorer tabs (`?tab=`): `clubs`, `players`, `matches`, `lab` (Feature lab) and `sources` on the
Football-Data / Understat archive (`src/api/explorer.py`); `match` (Match centre), `shots` (Shot map)
and `profiles` (players, coaches, clubs) on FotMob (`src/api/fotmob.py`,
`frontend/src/components/explorer/fotmob/`, a separate 14 KB lazy chunk). Shared pieces: `ui.tsx`
(KitStrip, PageHeader, Section, notes), `explorer/charts.tsx` (ChartFrame with a values-table twin,
Segmented, Tip), `explorer/data.ts` (useQuery, useParam for URL state, formatters),
`fotmob/Pitch.tsx` (105 x 68 m pitch, shot discs sized by xG, density grid, goal-mouth view). Navbar
status and freshness: `Navbar.tsx`, `DataStatus.tsx`; boot animation `Splash.tsx`.

Conventions worth keeping: every number is tabular (`.num`); clubs always show a `KitStrip`; colour
means a club or a status only; detail opens in place (no dialogs); URL holds view state (the FotMob
tabs use `match`, `fseason`, `fteam`, `person`, `club`; `team` and `season` belong to the older
explorer tabs and survive tab switches); every chart has a "Show values" table.

Known frontend issues and ideas (not yet worked on):
- 12 of the 42 FotMob clubs have no entry in `utils/teamUtils.ts` CLUB_BRANDING (Birmingham,
  Blackburn, Blackpool, Bolton, Cardiff, Huddersfield, Middlesbrough, QPR, Reading, Stoke, Swansea,
  Wigan), so they show the grey fallback kit in the FotMob views. FotMob match pages carry team colours
  that could fill this from a source instead of by hand.
- The explorer has 8 tabs; on phones they scroll sideways. The two match views (Matches on
  Football-Data, Match centre on FotMob) overlap and could be merged or cross-linked.
- `src/models/predict_fixture.py` sets a placeholder matchweek of 28 for custom fixtures; check that no
  view shows it as fact (the Home slate already shows `kickoff_utc`; the Fixtures view shows "MW" from
  the match record).
- Coach spells split whenever a stand-in is listed (as FotMob records it); the page says so.
- The FotMob options request loads every FotMob table on first use (about 6 s), then answers in
  milliseconds; a loading state covers it.
- Backend endpoints the UI no longer calls (kept, tested): `/api/data/features/summary`,
  `/api/data/features/query`, `/api/data/coverage`, `/api/pipeline/run`, and
  `/api/data/teams/tactical-profile` (returns 410, retired).

Browser checks: the browser-harness skill drives the user's Chrome (`new_tab`, `goto_url`, `js`,
`capture_screenshot(path, max_dim=...)`). Vite is pinned to 127.0.0.1 because `localhost` bound IPv6
only on this machine. If charts show axes but no marks, the Chrome window is minimised; restore it.

## Other open items

1. Schedule the daily FotMob injury snapshot (user approval needed).
2. Season-boundary refit of the score model and a benchmark rerun (summer 2027).
3. Optional: a Transfermarkt-Understat player crosswalk before showing player market values from
   Transfermarkt (SciSports values from FotMob are already shown on Profiles); review or retire the
   legacy MatchMLP/ensemble code, which is now only a benchmark comparison.

Superseded reports and guides are in [`archive/`](archive/README.md).
