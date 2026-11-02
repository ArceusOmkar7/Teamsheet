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
- [ ] TeamSheet GCP deployment — single development VM, November 2026
  - [x] Select the initial compute envelope: Delhi (`asia-south2`) Spot `n2-standard-2` (2 vCPU, 8 GiB RAM), static public IP, and 480 running hours/month. The calculator estimate with a 16 GiB balanced persistent disk is $8.67/month before variable egress, snapshots, and logging.
  - [x] Select storage: user approved a 30 GiB standard persistent disk. The 5.3 GB local checkout is about 4.0 GB CUDA development environment and 1.1 GB data; deployment uses a fresh CPU-only environment instead of copying `.venv`.
  - [x] Select daily availability: start about 09:00 IST and stop about 01:00 IST. Configure the Compute Engine instance schedule in `Asia/Kolkata` with 08:45 start and 00:45 stop to allow for scheduler delay.
  - [ ] Preflight the repository for deployment: record the current Git state; classify the 5.3 GB local footprint into required production data/models versus `.venv`, `node_modules`, caches, tests, Git history, and logs; measure the staged runtime/image size; build the frontend; and verify the production API health endpoint. Do not deploy uncommitted work accidentally.
  - [ ] Create a production runtime separate from `run.py`: one long-running FastAPI/Uvicorn service and a static built frontend behind a reverse proxy. Keep ingestion/forecast rebuilding as an explicit scheduled job; `run.py` remains the development convenience command because it refreshes sources and starts Vite.
  - [x] Add minimal deployment artifacts: CPU-only Python installation guidance, direct PyTorch runtime declaration, systemd API/refresh/timer units, Nginx Cloudflare-origin configuration, environment template without secrets, and deployment/verification documentation under `deploy/gcp/`.
  - [x] Create the VM in GCP project `portfolio-hosting-stuff`: `teamsheet` is running in `asia-south2-b` on Ubuntu 24.04 Minimal as a Spot `n2-standard-2`, with termination action `STOP`, a 120-second preemption notice, graceful shutdown, a 30 GiB standard persistent disk, static Standard-tier IPv4 `34.0.15.154`, HTTP/HTTPS firewall tags, no backups, and Ops Agent disabled.
  - [x] Verify browser-based SSH access and confirm the boot disk, memory, and operating system from inside the VM before installing the application: Ubuntu 24.04.5 LTS, 29 GiB usable root filesystem with 27 GiB free, 7.7 GiB RAM, and no swap.
  - [ ] Configure the VM’s daily start/stop resource policy and verify that a stopped VM retains the persistent disk and resumes the services cleanly. Accept that a Spot VM can also stop without notice.
  - [ ] Configure the public edge: use `teamsheet.omkarmahindrakar.tech` on the existing Cloudflare zone, point its proxied `A` record to the VM's static IPv4, then install the committed Nginx configuration and a Cloudflare Origin Certificate with Full (strict) TLS. Use the static IP only for a short private smoke test.
  - [x] Publish the reviewed `feat/gcp-deployment` branch to `git@github.com:ArceusOmkar7/Teamsheet.git` and clone it cleanly into `/opt/teamsheet` using a repository-scoped read-only deploy key. The checkout is 25 MiB and tracks `origin/feat/gcp-deployment`.
  - [x] Transfer the gitignored production `data/` separately after the CPU-only runtime and frontend build have been verified: the 1.2 GiB archive extracted under `/opt/teamsheet/data`, and `data/processed/football_pred.db` is present.
  - [ ] Set cost controls: project-scoped budget alerts at $7.50, $9.00, and $9.50; use a spend-cap budget if the billing account offers it. Reconcile the first week’s actual charges against the $8.67 estimate before adding GNIEM or increasing storage.
  - [ ] Validate the deployment: HTTPS/API health check, first cold start after the nightly stop, one manual Spot-stop recovery rehearsal, frontend smoke test, and a full refresh job with logs inspected. Success is TeamSheet available during the intended window without a forecast/refresh failure or budget overrun.
- [x] Audit available explorer data and prepare a fan-first expansion plan centred on team/player comparisons, with advanced options and official FPL profile/photo references (18 October; docs/data_explorer_plan.md).
- [x] Deliver the explorer query foundation and first usable Teams/Players comparisons: deduplicated matches, eligible player observations, real comparisons/trends, FPL portraits and fantasy price, filters, URL state, paginated rows and full-filter CSV. Remove arbitrary tactical profiles and fix legacy query counting/pagination (#0027/#0028).
- [x] Add filtered league rankings, season coverage counts for results/xG/player observations, and Advanced analysis for six registered pre-match metrics with axis/range controls, scatter, histogram, quartile box/summary, exact rows and matching CSV. Nine source-backed explorer tests, TypeScript checks and the final Vite build pass.
- [x] Explorer + landing redesign (28 Oct, #0037/#0038): Home landing view, freshness moved to navbar popover + Explorer > Sources, first-load splash, explorer rebuilt as Clubs/Players/Matches/Feature lab/Sources with Recharts (lazy chunk), match stats/cards/odds/HT/referee/weather 2005/06+, squad values, 20 grouped features, upset ordering. PRODUCT.md updated to the score model (29 Oct); the suspected predictor name mojibake was a diagnostic artefact (cp1252 stdin), not a bug. Open follow-up: Transfermarkt player values need a TM-Understat crosswalk under the existing acceptance rules.
- [ ] Optional explorer follow-up: richer FPL statistics mode, flexible multi-provider datasets and broader multi-season/metric-specific coverage analysis. See docs/data_explorer_plan.md for the exact delivered scope. Preserve the frozen forecast protocol.
- [ ] FotMob pilot (user decision 29 Oct: scrape despite ToS, educational, page HTML only, never /api/*). Exploration done: docs/fotmob_source_assessment.md (match pages via /match/{id}; xG tier 2020/21+; historical injury lists leaky, forward snapshots only; per-match coach 2010/11+; player pages with dated SciSports values/career; optaId = FPL code). Fetcher done (src/data_collection/fotmob_fetcher.py: 6,161 match pages in 15 min, 8 workers; 6,049 matches join Football-Data with 0 score mismatches; 111 2010/11 pages missing on FotMob)
  - [x] Run --players (3,822 people, 13.7 min) and parse into tables (src/data_collection/fotmob_tables.py; shot goals == score 2,365/2,365, xG corr 0.937 vs Understat) (29 Oct)
  - [x] Crosswalks: fotmob_match_crosswalk.csv (6,049 to Football-Data, 2,360/2,360 to processed match_id), fotmob_player_crosswalk.csv (583 linked to FPL/Understat; current-season FPL only) (29 Oct)
  - [x] Pre-kickoff injury snapshot: fotmob_fetcher --snapshot (29 Oct; 8 matches, 72 players)
  - [ ] Schedule --snapshot daily (not yet scheduled; needs user OK)
  - [ ] Historical player crosswalk beyond current FPL (FotMob optaId to Understat for retired players)
  - [x] Pre-registered b2 tests (29 Oct): b2-17 FotMob xG/xGOT Elo, b2-18 combinations, b2-19 committees/bagging, b2-20 congestion/manager/expected-XI rating. None beats production (odds_elo_poisson_sot_elo); see docs/phase_b2_findings.md
  - [x] FotMob explorer: Match centre, Shot map, Profiles tabs (29 Oct)
- [x] Fix live-snapshot coverage mismatch and completed-ingestion metadata; finish player tooltips/Humanizer copy and in-app desktop/mobile checks (2026-10-18 evening, issues #0024/#0025; docs/player_projection_recovery.md).
- [x] Settle the registered forecasts when final source confirmation arrives and ingest the missing results when required match coverage is published. Done 2026-10-27: Football-Data and Understat both at 80 results (latest 2026-10-25), processed coverage complete, all 5 recorded forecasts settled under the unchanged protocol (interim descriptive only). Stale soccerdata league cache fixed and guarded (#0030).
- [ ] Phase B2 research experiments from docs/domain_knowledge.md (27 Oct research pass; evidence-graded). Pre-register each, expanding folds on 2005/06+ history, paired log loss/RPS vs de-vigged pre-closing and closing odds; never touch pinned live-evaluation files. Priority order:
  - [x] Walk-forward harness: experiments/b2_harness.py (committed-spec check, expanding season folds 2010/11-2024/25, leak probe, paired week bootstrap), specs in experiments/b2/preregistered/, reports in experiments/b2/results/ (27 Oct)
  - [x] b2-01a de-vig methods: no detectable difference (|diff| <= 0.0002, all CIs include 0); proportional stays default, Shin for avg closing (27 Oct)
  - [x] b2-01b AH + over/under implied 1X2 (src/models/ah_market.py, market table experiments/b2_markets.py): no detectable difference vs same-source de-vigged 1X2 (+0.0006 [-0.0003, +0.0017]); de-vigged 1X2 stays the market prior (27 Oct)
  - [x] b2-02 market-anchored stack (src/models/market_stack.py): Elo adds nothing to pre-closing odds; recalibrating the market hurts, so added value is measured with the market anchored (27 Oct)
  - [x] b2-03 ratings (src/models/ratings.py): odds-derived Elo beats goal-margin Elo (-0.0066 [-0.0108, -0.0028]) and becomes the default rating covariate; pi-ratings tie; no rating adds to pre-closing odds (27 Oct). Summary in docs/phase_b2_findings.md
  - [x] b2-05 xG-driven Elo (2017/18-2024/25 folds): adds nothing to odds Elo (-0.0006 [-0.0026, +0.0014]); alone it ties odds Elo (27 Oct)
  - [x] Preseason priors (prior rating + squad market value; promoted-club shrinkage). Terms checked 27 Oct: Transfermarkt T&C 11.1 bans scraping and ML training on its content; dcaribou CC0 snapshot frozen at 2026-06-12. User decided 27 Oct to scrape anyway (educational, user accepts responsibility): src/data_collection/transfermarkt_fetcher.py collects clubs, squads, dated player values and transfers 2005/06-2026/27 into data/raw/transfermarkt/ (dcaribou CC0 snapshot for history + parallel scrape of gaps and current squads, ~17 min). Done: src/features/squad_value.py (exact club table validated in 22 seasons). b2-04: squad value adds nothing to odds-derived Elo (+0.0002 [-0.0006, +0.0010]); not adopted
  - [x] b2-12 fitted player ratings (28 Oct): ridge plus-minus on xG for confirmed XI +0.0012 [-0.0019, +0.0040], expected XI +0.0013 [-0.0033, +0.0055]; not added
  - [x] b2-08 score-matrix draw model (28 Oct): Poisson score matrix on odds Elo beats the odds-Elo logit -0.0035 [-0.0050, -0.0019]; the gain is the score structure, not the inflation term. Default B2 rating model now odds_elo_poisson_diag
  - [x] b2-07 odds Elo in the production features (28 Oct): swap -0.0066 [-0.0122, -0.0008] vs production recipe -> odds Elo replaces the result Elo in the production feature set; odds-Elo logit alone still beats every ensemble variant
  - [x] Production switched to the odds-Elo score model (28 Oct, b2-09: -0.0234 [-0.0358, -0.0119] vs odds-Elo GBDT); benchmark 2025/26 1.0217 vs ensemble 1.0402, Bet365 1.0185
  - [x] b2-06b TabPFN v3.5: beats GBDT -0.0101 [-0.0167, -0.0034] but +0.0199 behind the score model; not used
  - [x] b2-14 TabNet, nine variants (29 Oct): all behind the score model; best Elo-only from 2007/08 +0.0053 [+0.0005, +0.0101], best on 61+odds Elo (5 seeds) +0.0346; not used, TabNet line closed
  - [x] b2-13/b2-13b autoencoder (28 Oct): 8-d code +0.0014 [-0.0052, +0.0085], best variant latent 2 -0.0016 [-0.0046, +0.0017]; not added
  - [x] b2-15 redundant features removed + autoencoder/PCA code + TabNet (29 Oct): the 61 have rank 54, 14 redundant (REDUNDANT_FEATURES); best score model + latent-2 code -0.0013 [-0.0051, +0.0031], TabNet on codes +0.013 to +0.020; none added, line closed
  - [x] b2-16 Football-Data match statistics 2005/06+ (29 Oct): shots-on-target Elo in the score model -0.0013 [-0.0025, -0.0001] vs odds_elo_poisson_diag (12/15 seasons better; post-hoc Bonferroni 97.5% [-0.0027, +0.0001]; retrospective -0.0016 [-0.0070, +0.0040]); last-10 form +0.0023, not added; TabNet with stats still behind
  - [x] Production score model now odds_elo_poisson_sot_elo (29 Oct, user decision): src/models/score_model.py covariates odds_elo_diff + sot_elo_diff (SoT from E0 files, current season from combined_football_data.csv), refit 2007/08-2025/26, benchmark 2025/26 1.0201 vs b2-09 model 1.0217 (-0.0016 [-0.0062, +0.0028]); protocol-frozen files untouched
  - [ ] Refit the score model at each season boundary (python -m src.models.score_model --fit) and rerun the benchmark
  - [x] b2-10 match importance -0.0005 [-0.0014, +0.0002] and no-crowd term +0.0002 [-0.0000, +0.0004] (28 Oct); neither added
  - [x] Learner swap b2-06 (27 Oct): TabPFN v2 -0.0104 [-0.0206, +0.0002] vs GBDT ensemble (CI includes 0), TabM worse; GBDT stays. All learners trail odds_elo_lr alone. b2-06b v3.5 done (see below)
  - [x] b2-11/b2-11b context checks (28 Oct): rest +0.0003, referee +0.0004, weather +0.0041 (worse); none added. European midweek untestable (no source)
  - User decisions 2026-10-27: try every learner (TabPFN v3.5/v2, TabM, current GBDT) and keep whichever wins on accuracy + feasibility; add Transfermarkt squad values (check site terms, prefer an existing CC0 dataset such as dcaribou/transfermarkt-datasets before scraping).
- [x] Upcoming slate fed from the newest complete live snapshot's FPL fixtures (unplayed, future kickoff, hash-validated); empty if that snapshot fails validation (27 Oct, #0036). Cards still need `python -m src.pipeline.fixture_pipeline` or POST /api/pipeline/run to be generated.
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

## Status snapshot (2026-10-18 evening)

Read [the current handoff](../docs/HANDOFF.md) before continuing. This snapshot
supersedes the 12 October operational status; dated experiment reports remain historical.

- Phase A audit and processed-game player coverage are complete. Issue #0005 is
  closed; the constant-feature guard passes normally. Real source gaps remain explicit.
- Phase B research is complete. The selected xG Poisson retrospective log loss was
  1.0349 versus production ensemble 1.0402 and Bet365 pre-closing 1.0185. No reliable
  improvement was established and no replacement match model was promoted.
- Separate appearance-conditional player projections are restored. Observed SOT is
  not fabricated. History dates, limitations, freshness and column tooltips are visible.
- Last checked at about 21:09 IST: live Understat has 68 completed results, while
  Football-Data and processed data have 60 through 12 October. Eight results remain
  outside processed coverage; their FPL completion was provisional, not final.
- The four original prospective forecasts remain intact and unscored. Recheck final
  source confirmation and ingest real missing metadata before claiming completion.
  Do not alter the frozen protocol or tune/promote from interim results.
- Current work is on `codex/live-evaluation`, not merged into main or pushed during
  this work. Data and the ledger are gitignored. Preserve local artifacts.
- Pending production work includes legacy MatchMLP review/retraining or retirement,
  custom-fixture matchweek/weather placeholders, and scheduled ingestion. No real
  injury data or confirmed-lineup model is claimed. Later roadmap phases remain open.
- Latest checks: 63 unique targeted tests passed, followed by a successful rerun of
  the 19 ingestion tests after the final metadata fix; TypeScript and Vite build passed.
  Desktop and mobile-viewport checks passed in the in-app browser.

## Active roadmap (audit 2026-10-06; status updated 2026-10-18)
Working rules: one branch per phase; code commits and data commits are separate (`feat/fix/test:` vs `data:`); a commit at the end of every numbered step; never commit videos, NDA material or credentials (the SoccerNet password lives only in the user's environment, never in the repo or projectmem).

- [x] Phase A - Data integrity & trustworthy evaluation (original branch `phase-a-data-integrity`; live coverage follow-up on `codex/live-evaluation`)
  - [x] A0: Hygiene - .gitignore for data/raw/soccernet_video, *.mkv, model/HF caches; document the data-vs-code commit convention; snapshot current data/ as the last "pre-refresh" commit so any change in numbers can be traced
  - [x] A1: Constant-feature guard test (fail if any model feature has std==0 within a season) + fix silent `except` in `update_pipeline.sync_understat_delta` (player-log failures must raise/report, not print a Notice) (#0005)
  - [x] A2: Refresh and validate Understat player logs, rebuild features, and close #0005. As of 18 October, all 60 processed 2026/27 games have player/xG coverage; 154 rows from five games remain quarantined pending real match metadata. The raw player cache covers 65 completed games; the live result snapshot covers 68. Missing new results remain an ingestion follow-up, not fabricated historical features. Understat supplies historical player observations; current FPL snapshots supply roster links.
  - [x] A3 (done: 481 links via Reep + exact-name fallback, 7 in review file, squad_membership.csv): Player ID crosswalk FPL <-> Understat (candidate: Reep register, reep.football / withqwerty/reep, README says CC0; EPL Understat-ID coverage unverified; fallback name+team+season fuzzy match with manual-review file) and `squad_membership(player_id, team_id, from_date, to_date)` seeded from Transfermarkt datasets (dcaribou, CC0, snapshot ends 2026-07-06, updates paused) + FPL bootstrap `team` snapshots (#0004). No injury snapshot job (user decision 2026-10-06): we have no real-time or historical injury data and must not claim any
  - [x] A4 (done: src/features/expected_xi.py; production models NOT yet retrained on the new features - do that in A5): Expected XI without post-hoc pool: candidate pool = squad membership as of T-24h minus known unavailable; position-constrained XI (1 GK + formation); retrain features (#0006, #0004)
  - [x] A5 (done: src/models/benchmark.py, docs/benchmark_2025_2026.md; ensemble retrained, T fit without holdout; ClubElo not added - API reportedly gated): Benchmark fix - relabel; add B365 open/close, Pinnacle close (flag partial coverage), market-average open/close, simple LR(elo_diff), Dixon-Coles, own-results Elo; report log loss + RPS + paired-bootstrap CIs vs market; fit temperature inside folds (#0007). ClubElo CSV API reported gated/502 (soccerdata issue #977, 2026-09) and FiveThirtyEight SPI is shut down: archive any ClubElo pages/history we can still get, treat SPI as pre-2025 only. FBref advanced stats reportedly removed 2026-01 (secondary source), so do not plan on FBref xG/PPDA
  - [x] A6 (done 2026-10-11): Docs/plan cleanup - correct stale numbers (0.9416/56.58% line below is the OLD 2024/25 holdout), rename or remove the Phase 6 'SoccerNet/SkillCorner' claims, record results (#0008)
- [x] Phase B research - Historical results/odds/xG backfill and chronological baseline comparisons complete (18 October; docs/phase_b_findings.md). No replacement match model promoted.
- [ ] Phase B follow-up / production decisions - Continue the frozen prospective evaluation; settle confirmed outcomes without replacing forecasts; review remaining legacy model components before deployment changes.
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
- [x] Phase 1B: Automated Daily Delta Ingestion Pipeline (Up to Sept 19, 2026) — Zero-redundant-request guarantee (HTTP HEAD check), selective delta fetching across 2025-2026 and 2026-2027 (2,320 total matches), transfer continuity handling (personal form follows player), promoted club mappings (Sunderland, Coventry, Hull), and non-blocking FastAPI startup background sync. HISTORICAL: source verification now uses HTTP validators tied to the cached-file hash; old counts and the zero-redundant-request claim are not current operational guarantees.
- [x] Phase 1C: Promotion & Relegation Awareness Engine — Dynamic SQLite team status tracking (20 active 2026/27 clubs, 3 promoted clubs, 10 relegated clubs), optgroup dropdowns in React frontend, and automated relegation_warning historical benchmark notifications in inference engine.
- [x] Phase 2: Target Label Creation, Data Quality Fixes, and Comprehensive EDA
- [x] Phase 3: Leak-free Feature Engineering Pipeline (Dynamic Elo, Exposure-weighted per-90s, Schedule adjustments, Expanding role z-scores, Expected XI aggregations)
- [x] Phase 4: Baseline Models & Machine Learning Benchmarking suite with ablation study on 2024/25 holdout test set
- [x] Phase 5: Deep Learning & Calibration — PyTorch Multi-Task MatchMLP & PlayerMLP walk-forward validation, Temperature Scaling calibration (ECE reduction to 0.1141), artifact persistence, and end-to-end fixture prediction engine (`predict_fixture.py`)
- [x] Phase 5D: Simplex-Weighted Ensemble & Production Deployment (CatBoost + XGBoost + MatchOrdinalNet + LightGBM, LogLoss 0.9416, Brier 0.5513, Acc 56.58%, draw recall 33.33%) -- HISTORICAL: 2024/25 holdout before the audit; not current
- [x] Phase 5E: Model Retraining & 2025/26 Holdout Benchmarking (2,320 Matches) — Updated chronological splits (Train: 2020/21-2023/24, Val: 2024/25, Test Holdout: 2025/26), expanded walk-forward validation from 3 to 5 folds, retrained PlayerMLP, MatchMLP, and production Ensemble (CatBoost, XGBoost, LightGBM, MatchOrdinalNet) + Two-Stage GD regressor. Solved temperature scaling trap via out-of-fold calibration (T=1.0533, ECE=0.0343). Simplex Ensemble achieves LogLoss 1.0426 and Macro F1 37.78% on 2025/26 holdout (beating Bet365 market odds 36.52%). Fully documented in docs/archive/retrained_2026_benchmark_results.md. -- SUPERSEDED 2026-10-11: those numbers used leaky lineup features, constant 2025/26 player features and a holdout-fitted temperature; the Macro F1 'beat' compared a draw-boosted rule with market argmax. Current: docs/benchmark_2025_2026.md
- [x] Phase 8 MVP: Full-Stack Tactical Dashboard (React + TypeScript + Vite + Tailwind frontend + FastAPI backend serving production ensemble inference and interactive fixture comparison)
