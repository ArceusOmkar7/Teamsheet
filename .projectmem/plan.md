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
- [ ] Phase 6 — Tabular Enrichment: Integrate SoccerNet action spotting labels (free, no NDA) + SkillCorner Open tracking coords + StatsBomb Open freeze-frames as new event-stream and spatial features in match_features pipeline
- [ ] Phase 6 — Fused model: Extend MatchMLP/PlayerMLP to accept SoccerNet-derived feature block; ablation vs. tabular-only baseline
- [ ] Export trained models into ONNX runtime format for ultra-fast pre-match scoring
- [ ] Add automated fixture prediction pipeline running T-24h and T-60min automated updates

## Future phases (post tabular excellence)
- [ ] Phase 7 — SoccerNet Video Integration: NDA approved (access via HuggingFace `huggingface-cli login` + `pip install SoccerNet` from PyPI — do NOT use pip URL from NDA email, use official PyPI). Cross-reference 550+ match recordings with statistical match data; extract VLM/CV tactical features; fuse with tabular model via cross-attention layer
- [ ] Phase 8 — Unified Dashboard (Streamlit MVP → React+FastAPI): Pre-match prediction cards, in-match live stats overlay, post-match analysis view, player heatmaps from tracking data, pitch simulation from SoccerNet coordinates
- [ ] Phase 8 — Live pipeline: Automated T-24h and T-60min fixture prediction scheduler with WebSocket event push to dashboard

## Someday / maybe
- [ ] Multi-league expansion beyond English Premier League (La Liga, Bundesliga, Serie A, Champions League)
- [ ] GNN for inter-player passing network tactical matchup modeling

## Shipped
- [x] Phase 1: Data Collection & Ingestion (1,900 matches, 55,174 player logs across 5 EPL seasons, weather, odds, availability)
- [x] Phase 2: Target Label Creation, Data Quality Fixes, and Comprehensive EDA
- [x] Phase 3: Leak-free Feature Engineering Pipeline (Dynamic Elo, Exposure-weighted per-90s, Schedule adjustments, Expanding role z-scores, Expected XI aggregations)
- [x] Phase 4: Baseline Models & Machine Learning Benchmarking suite with ablation study on 2024/25 holdout test set
- [x] Phase 5: Deep Learning & Calibration — PyTorch Multi-Task MatchMLP & PlayerMLP walk-forward validation, Temperature Scaling calibration (ECE reduction to 0.1141), artifact persistence, and end-to-end fixture prediction engine (`predict_fixture.py`)
