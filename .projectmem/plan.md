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
  - [x] 6A: Tabular Enrichment (SoccerNet Action Spotting + SkillCorner Open Tracking + StatsBomb 360 Freeze-Frames)
  - [x] 6B: Fused Multimodal Ensemble & 2025/26 Holdout Ablation Benchmark
  - [x] 6C: Production ONNX Runtime Acceleration & Parity Verification
  - [x] 6D: Automated Fixture Prediction Pipeline (T-24h Expected XI & T-60min Confirmed XI)
  - [x] 6E: Interactive Data Explorer & Freeze-Frame Tactical Pitch Visualizer (Frontend & FastAPI)

## Future phases (post tabular excellence)
- [ ] Phase 7 — SoccerNet Video Integration: NDA approved (access via HuggingFace `huggingface-cli login` + `pip install SoccerNet` from PyPI — do NOT use pip URL from NDA email, use official PyPI). Cross-reference 550+ match recordings with statistical match data; extract VLM/CV tactical features; fuse with the neural network components (MatchOrdinalNet) via cross-attention layer
- [ ] Phase 8 — Unified Dashboard Enhancements: The React+FastAPI MVP is complete. Next: Add in-match live stats overlay, post-match analysis view, player heatmaps from tracking data, pitch simulation from SoccerNet coordinates
- [ ] Phase 8 — Live pipeline: Automated T-24h and T-60min fixture prediction scheduler with WebSocket event push to dashboard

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
- [x] Phase 5D: Simplex-Weighted Ensemble & Production Deployment (CatBoost + XGBoost + MatchOrdinalNet + LightGBM, LogLoss 0.9416, Brier 0.5513, Acc 56.58%, draw recall 33.33%)
- [x] Phase 5E: Model Retraining & 2025/26 Holdout Benchmarking (2,320 Matches) — Updated chronological splits (Train: 2020/21-2023/24, Val: 2024/25, Test Holdout: 2025/26), expanded walk-forward validation from 3 to 5 folds, retrained PlayerMLP, MatchMLP, and production Ensemble (CatBoost, XGBoost, LightGBM, MatchOrdinalNet) + Two-Stage GD regressor. Solved temperature scaling trap via out-of-fold calibration (T=1.0533, ECE=0.0343). Simplex Ensemble achieves LogLoss 1.0426 and Macro F1 37.78% on 2025/26 holdout (beating Bet365 market odds 36.52%). Fully documented in docs/retrained_2026_benchmark_results.md.
- [x] Phase 8 MVP: Full-Stack Tactical Dashboard (React + TypeScript + Vite + Tailwind frontend + FastAPI backend serving production ensemble inference and interactive fixture comparison)
