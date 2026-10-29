# Rebuilding `data/` from scratch

`data/` is not tracked in git. Everything in it is regenerated from public sources by the pipeline below
(verified 2026-10-12 from an empty `data/` folder: player features identical to the previously committed data;
weather for 74 Nottingham Forest / West Brom home matches was corrected, see note).

## Steps

`python run.py --ingest-only` runs steps 1–3 plus Transfermarkt, FotMob and the fixture
cards in one go. It skips step 2 when the file already exists and never runs the
optional step 4. A first run from an empty `data/` should take about 1.5 hours. That
estimate adds up the step timings measured separately (Understat ~40 min, FotMob
~29 min, Transfermarkt ~17 min) and has not been run end to end. With caches in
place it took 8.5 min on 29 Oct 2026. The individual commands:

```bash
# 1. Results, odds, weather, FPL snapshot, Understat schedule + player logs, crosswalk, schema, features
python -m src.data_collection.update_pipeline

# 2. StatsBomb 360 open-data freeze frames for the data-explorer demo (Euro 2024; not a model input)
python scripts/extract_real_statsbomb_360.py

# 3. Verified 2005/06-2025/26 results, odds and xG (data/phase_b/history.csv). The production
#    match model reads it for its odds-Elo ratings, and the E0 season files this step caches in
#    data/phase_b/raw for its shots-on-target ratings, so the API needs both.
python -m src.data_collection.historical_backfill

# 3b. Transfermarkt clubs, squads and dated values for the explorer (cached after the first run)
python -m src.data_collection.transfermarkt_fetcher

# 3c. FotMob match, team, player and coach pages 2010/11+ (cached), the explorer tables built from
#     them, and the pre-kickoff injury snapshot of the next 3 days
python -m src.data_collection.fotmob_fetcher 2010 2026 --players
python -m src.data_collection.fotmob_tables
python -m src.data_collection.fotmob_fetcher --snapshot 3

# 3d. Upcoming fixture cards
python -m src.pipeline.fixture_pipeline

# 4. (Optional) refit the production score model at a season boundary, retrain the previous
#    ensemble (kept as a benchmark comparison) and rebuild the benchmark report
python -m src.models.score_model --fit
python -m experiments.run_phase5d
python -m src.models.benchmark
```

Step 1 takes roughly 40 minutes on a first run, mostly the per-match Understat player-log scrape
(about 2,300 requests, resumable: rerun the same command after an interruption and it skips matches already
saved in `data/raw/stats/understat_player_match_logs_new_raw.csv`).

## Sources

| Source | What | Notes |
|---|---|---|
| football-data.co.uk | Results, shots, corners, bookmaker odds | `B365H/D/A` are pre-closing (Fri/Tue) odds; `...C...` columns are closing |
| Understat (via soccerdata) | Match xG, per-match player logs | 2026/27 player logs not available on Understat yet |
| Open-Meteo archive | Kick-off weather at the stadium | |
| FPL `bootstrap-static` | Current squads and status | Single snapshot; no historical injury data (FotMob snapshots collect it forward only) |
| Reep register (CC0) | FPL <-> Understat player ID keys | Trimmed to `data/raw/reep/reep_player_keys.csv` |
| StatsBomb open data | Two Euro 2024 matches, 360 freeze frames | Demo only |
| Transfermarkt (dcaribou CC0 snapshot + scrape) | Clubs, squads, dated player values, transfers 2005/06+ | Terms forbid scraping; user decision of 27 Oct 2026. Explorer squad values |
| FotMob page data | Matches 2010/11+ (line-ups, coaches, events, team stats; shots and xG from 2020/21), players, coaches, clubs, pre-kickoff injury snapshots | Terms forbid scraping; user decision of 29 Oct 2026. Explorer Match centre, Shot map, Profiles. Details: `docs/fotmob_source_assessment.md` |

## Weather note

Before 2026-10-12 the committed weather file had 74 rows (57 Nottingham Forest, 17 West Brom home matches)
labelled `Unknown Stadium`, fetched with fallback coordinates. A fresh run uses the City Ground and
The Hawthorns coordinates from `src/utils/config.py`, so those rows differ from older snapshots.
