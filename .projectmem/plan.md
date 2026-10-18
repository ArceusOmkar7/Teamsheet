# football_pred — plan

> Editable **intent** file: ideas + plans — what we *mean to do*.
> This is NOT the event log. `events.jsonl` -> `summary.md` records what
> *happened*; this file records what we *intend*. The AI reads it at
> session start and edits it directly (like `PROJECT_MAP.md`): add ideas
> and plans, check items off, move done work down to Shipped. Plans are
> never logged as events.

## Ideas
- Real-time odds market arbitrage & value bet detection engine
- Transformer-based sequence encoder (Temporal Fusion Transformer) for player form trajectories
- Graph Neural Network (GNN) modeling inter-player passing networks and tactical matchups

## Active plans
- [x] Fix live-snapshot coverage mismatch and completed-ingestion metadata; finish player tooltips/Humanizer copy and in-app desktop/mobile checks (2026-10-18 evening, issues #0024/#0025; docs/player_projection_recovery.md).
- [ ] Settle the four registered forecasts when final source confirmation arrives and ingest the missing results when required match coverage is published. Evening 2026-10-18 check: eight source results missing from processed data; keep the registered protocol unchanged.
- [x] Restore sourced appearance-conditional player projections, validate chronologically, expose freshness/coverage in the UI, and audit the five unconfirmed results (2026-10-18; docs/player_projection_recovery.md). The source gap remains pending provider completion confirmation; no forced merge.
- [x] Phase 5A: Fast Wins (No New Features, Training Changes Only)
  - [x] 5A-1: Class-weighted Loss & Draw Weight Tuning (Neural Net + Tree/LogReg baselines)
  - [x] 5A-2: Decision Threshold Tuning & Probability Rebalancing on validation folds
  - [x] 5A-3: Multi-task Loss Balancing (Goal Difference weight w_gd, Total Goals auxiliary head)
- [x] Phase 5B: Feature Engineering - The Missing Signals
  - [x] 5B-1: Style & Tactical Matchup Features (PPDA diff, directness, set-piece exposure)
  - [x] 5B-2: Lineup Quality & Depth Differentials (bench strength, starter absence impact)
  - [x] 5B-3: Interaction & Non-linear Terms (Elo diff * rest diff, home advantage * home form)
  - [x] 5B-4: Feature Selection & Redundancy Pruning (drop collinear features, top-N tree selection)
- [x] Phase 5C: Architecture Experiments
  - [x] 5C-1: TabNet vs Modern GBDT vs ResNet for Tabular Data
  - [x] 5C-2: MatchMLP Architecture Exploration (wider/deeper, residual connections, dropout)
  - [x] 5C-3: Ordinal Classification Head for Goal Difference
- [x] Phase 5D: Ensembling & Stacking
  - [x] 5D-1: Level-1 Meta-Learner (Stacking LightGBM + XGBoost + MatchMLP + Logistic Regression)
  - [x] 5D-2: Two-stage Prediction (Classification -> Conditioned Goal Difference)
  - [x] 5D-3: Final Model Selection & Persisted Artifact Update
- [x] Phase 6 — Spatial-Temporal Fusion, Production Acceleration & Data Explorer
  - [x] 6A: Tabular Enrichment (SoccerNet Action Spotting + SkillCorner Open Tracking + StatsBomb 360 Freeze-Frames) -- CORRECTED 2026-10-11 (#0008): no SoccerNet/SkillCorner data was ingested; priors were hand-entered and the 6 'spatial' columns are proxies of goals/shots/xG/rest days. Freeze frames are real StatsBomb open data from two Euro 2024 matches (demo only)
  - [x] 6B: Fused Multimodal Ensemble & 2025/26 Holdout Ablation Benchmark -- superseded: gain was within noise and measured with leaky features
  - [x] 6C: Production ONNX Runtime Acceleration & Parity Verification
  - [x] 6D: Automated Fixture Prediction Pipeline (T-24h Expected XI & T-60min Confirmed XI)
  - [x] 6E: Interactive Data Explorer & Freeze-Frame Tactical Pitch Visualizer (Frontend & FastAPI)

## Status snapshot (2026-10-12, Phase A complete and pushed to origin/main)
- Phase A (A0-A6) done; issues #0004 and #0006-#0009 closed. #0005 stays open only because Understat has no 2026/27 player data yet (strict xfail guard test).
- data/ is NOT in git (gitignored, removed from history, force-pushed 2026-10-12). Rebuild: docs/DATA_SETUP.md
  (`python -m src.data_collection.update_pipeline` then `python scripts/extract_real_statsbomb_360.py`). Old history incl. data:
  Documents/Projects/football_pred_backup_2026-10-12.bundle.
- Current benchmark (docs/benchmark_2025_2026.md, `python -m src.models.benchmark`), 2025/26 holdout (380): ensemble log loss 1.0402 /
  RPS 0.2119 / argmax acc 49.21% / 0 draws predicted, T=0.9723; Bet365 pre-closing 1.0185; Bet365 closing 1.0131; market-average closing
  1.0118; LR(elo_diff) 1.0322; time-decayed Poisson 1.0425. Ensemble significantly worse than every full-coverage market
  (vs Bet365 pre-closing +0.0216 [+0.0020, +0.0399]); not distinguishable from LR(elo_diff) (+0.0080 [-0.0080, +0.0230]).
- Known open items: MatchOrdinalNet overconfident (1.19 log loss, worse than uniform) yet ~2.9% blend weight; MatchMLP/PlayerMLP
  checkpoints not retrained since Phase A; predict_fixture custom fixtures still hard-code matchweek=28 and fixed weather;
  pytest writes to data/ files (harmless now data/ is untracked); no injury data exists - never claim injury-aware predictions.
- Next: Phase B (simpler, stronger models + more history), see roadmap below.

## Active roadmap (audit 2026-10-06; see issues #0004-#0008 and the audit note)
Working rules: one branch per phase; code commits and data commits are separate (`feat/fix/test:` vs `data:`); a commit at the end of every numbered step; never commit videos, NDA material or credentials (the SoccerNet password lives only in the user's environment, never in the repo or projectmem).

- [ ] Phase A - Data integrity & trustworthy evaluation (branch `phase-a-data-integrity`)
  - [x] A0: Hygiene - .gitignore for data/raw/soccernet_video, *.mkv, model/HF caches; document the data-vs-code commit convention; snapshot current data/ as the last "pre-refresh" commit so any change in numbers can be traced
  - [x] A1: Constant-feature guard test (fail if any model feature has std==0 within a season) + fix silent `except` in `update_pipeline.sync_understat_delta` (player-log failures must raise/report, not print a Notice) (#0005)
  - [x] A2 (2025/26 done, 2026/27 pending: Understat has no 2026/27 matches with data yet; decision 2026-10-06: Understat only, FPL-Core-Insights excluded): Refresh player logs for 2025/26-2026/27 into a NEW raw dir, validate rows per match (~14-16 per team) before merging, rebuild features (#0005). Candidate sources (subagent research 2026-10-06, secondary-source summaries, re-verify before use): (a) Understat re-scrape via soccerdata 1.9.1 - same provider/IDs as history but scraper, terms unverified, and the earlier delta failed silently; (b) github.com/olbauday/FPL-Elo-Insights ('FPL-Core-Insights'): per-match playermatchstats with minutes_played, start_min, xg, xa for 2024-25..2026-27, updated twice daily, attribution requested, FPL-keyed. Decision pending: validate (b) against Understat on the 2024/25 overlap season before choosing; do not mix providers inside one feature without a calibration check
  - [x] A3 (done: 481 links via Reep + exact-name fallback, 7 in review file, squad_membership.csv): Player ID crosswalk FPL <-> Understat (candidate: Reep register, reep.football / withqwerty/reep, README says CC0; EPL Understat-ID coverage unverified; fallback name+team+season fuzzy match with manual-review file) and `squad_membership(player_id, team_id, from_date, to_date)` seeded from Transfermarkt datasets (dcaribou, CC0, snapshot ends 2026-07-06, updates paused) + FPL bootstrap `team` snapshots (#0004). No injury snapshot job (user decision 2026-10-06): we have no real-time or historical injury data and must not claim any
  - [x] A4 (done: src/features/expected_xi.py; production models NOT yet retrained on the new features - do that in A5): Expected XI without post-hoc pool: candidate pool = squad membership as of T-24h minus known unavailable; position-constrained XI (1 GK + formation); retrain features (#0006, #0004)
  - [x] A5 (done: src/models/benchmark.py, docs/benchmark_2025_2026.md; ensemble retrained, T fit without holdout; ClubElo not added - API reportedly gated): Benchmark fix - relabel; add B365 open/close, Pinnacle close (flag partial coverage), market-average open/close, simple LR(elo_diff), Dixon-Coles, own-results Elo; report log loss + RPS + paired-bootstrap CIs vs market; fit temperature inside folds (#0007). ClubElo CSV API reported gated/502 (soccerdata issue #977, 2026-09) and FiveThirtyEight SPI is shut down: archive any ClubElo pages/history we can still get, treat SPI as pre-2025 only. FBref advanced stats reportedly removed 2026-01 (secondary source), so do not plan on FBref xG/PPDA
  - [x] A6 (done 2026-10-11): Docs/plan cleanup - correct stale numbers (0.9416/56.58% line below is the OLD 2024/25 holdout), rename or remove the Phase 6 'SoccerNet/SkillCorner' claims, record results (#0008)
- [ ] Phase B - Better models (only after A): more history (pre-2020 results/odds/xG), Dixon-Coles / bivariate Poisson with time decay, tuned Elo, opponent-adjusted xG ratings, ordinal logit on ~10 features, market-aware stacking (model the residual on market logits); keep NN/GBDT only if they beat the simple models in a paired test
- [ ] Phase C - Real tactical data: replace the hand-typed priors with sourced per-match stats (e.g. PPDA, progressive passes) where a verified source exists; otherwise report Phase 6 as a negative result
- [ ] Phase D - Production hardening: model registry + versioned metadata, leak/drift monitors in the daily pipeline, calibration monitoring on live 2026/27 matches, API fields hide anything not sourced
- [ ] Phase E - Video/VLM interface prep (design before any video work): per-match feature-source interface with `as_of` timestamp + missingness mask; embedding slot in the fusion model; no same-match video as a pre-match feature (it contains the result)
- [ ] Phase F - SoccerNet / VLM (was Phase 7). Verified facts: SoccerNet_raw_HQ = 500 full matches, six leagues incl. Premier League, seasons 2014-2017 only, ~764 h, HQ video ~2.19 TB (720p ~995 GB, 224p ~182 GB), gated, research/non-commercial. It does NOT overlap the 2020-2026 tabular data, so (1) start from 224p/720p subsets or Action-Spotting/caption labels, not HQ; (2) learn team/tactical embeddings on 2014-17, evaluate via past-match descriptors only; (3) 2014-17 results/odds need to be backfilled to train/evaluate anything; (4) fusion via cross-attention only after a baseline shows video descriptors add signal
  - Compute constraint (user, 2026-10-06): no GPU budget for full-video training or high-resolution video. Work on small clips and small match subsets only: use the 224p videos (~182 GB total, download per-match, delete after feature extraction) or pre-cut 10 s clips, sample at low fps (<=2 fps), use frozen pretrained vision/VLM encoders for inference-only feature extraction (no fine-tuning of the video backbone), cache embeddings to disk, and cap the pilot at tens of matches. Success criteria for the pilot are small analyses (e.g. do per-team clip embeddings separate playing styles, does a rolling embedding add signal to the Elo/xG baseline on the 2014-17 matches), not end-to-end video training. Never commit videos or clip files (see .gitignore)
- [ ] Phase G - Dashboard (was Phase 8): post-match analysis view, player heatmaps from tracking data, live stats overlay
- [ ] Phase H - Live pipeline: automated T-24h and T-60min scheduler with WebSocket push

## Someday / maybe
- [ ] Multi-league expansion beyond English Premier League (La Liga, Bundesliga, Serie A, Champions League)
- [ ] GNN for inter-player passing network tactical matchup modeling

- [x] Phase 1: Data Collection & Ingestion (Original 1,900 matches, 55,174 player logs across 5 EPL seasons, weather, odds, availability)
- [x] Phase 1B: Automated Daily Delta Ingestion Pipeline (Up to Sept 19, 2026) — Zero-redundant-request guarantee (HTTP HEAD check), selective delta fetching across 2025-2026 and 2026-2027 (2,320 total matches), transfer continuity handling (personal form follows player), promoted club mappings (Sunderland, Coventry, Hull), and non-blocking FastAPI startup background sync.
- [x] Phase 1C: Promotion & Relegation Awareness Engine — Dynamic SQLite team status tracking (20 active 2026/27 clubs, 3 promoted clubs, 10 relegated clubs), optgroup dropdowns in React frontend, and automated relegation_warning historical benchmark notifications in inference engine.
- [x] Phase 2: Target Label Creation, Data Quality Fixes, and Comprehensive EDA
- [x] Phase 3: Leak-free Feature Engineering Pipeline (Dynamic Elo, Exposure-weighted per-90s, Schedule adjustments, Expanding role z-scores, Expected XI aggregations)
- [x] Phase 4: Baseline Models & Machine Learning Benchmarking suite with ablation study on 2024/25 holdout test set
- [x] Phase 5: Deep Learning & Calibration — PyTorch Multi-Task MatchMLP & PlayerMLP walk-forward validation, Temperature Scaling calibration (ECE reduction to 0.1141), artifact persistence, and end-to-end fixture prediction engine (`predict_fixture.py`)
- [x] Phase 5D: Simplex-Weighted Ensemble & Production Deployment (CatBoost + XGBoost + MatchOrdinalNet + LightGBM, LogLoss 0.9416, Brier 0.5513, Acc 56.58%, draw recall 33.33%) -- HISTORICAL: 2024/25 holdout before the audit; not current
- [x] Phase 5E: Model Retraining & 2025/26 Holdout Benchmarking (2,320 Matches) — Updated chronological splits (Train: 2020/21-2023/24, Val: 2024/25, Test Holdout: 2025/26), expanded walk-forward validation from 3 to 5 folds, retrained PlayerMLP, MatchMLP, and production Ensemble (CatBoost, XGBoost, LightGBM, MatchOrdinalNet) + Two-Stage GD regressor. Solved temperature scaling trap via out-of-fold calibration (T=1.0533, ECE=0.0343). Simplex Ensemble achieves LogLoss 1.0426 and Macro F1 37.78% on 2025/26 holdout (beating Bet365 market odds 36.52%). Fully documented in docs/retrained_2026_benchmark_results.md. -- SUPERSEDED 2026-10-11: those numbers used leaky lineup features, constant 2025/26 player features and a holdout-fitted temperature; the Macro F1 'beat' compared a draw-boosted rule with market argmax. Current: docs/benchmark_2025_2026.md
- [x] Phase 8 MVP: Full-Stack Tactical Dashboard (React + TypeScript + Vite + Tailwind frontend + FastAPI backend serving production ensemble inference and interactive fixture comparison)
