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
- [ ] Phase 5 Deep Learning: Tune PyTorch MatchMLP & PlayerMLP hyperparameter configurations (learning rate schedules, dropout, activation functions)
- [ ] Implement probability calibration (Isotonic Regression, Temperature Scaling) on neural net and ensemble predictions
- [ ] Build end-to-end inference script taking an upcoming match fixture and generating combined match and player prediction cards

## Next
- [ ] Export trained models into ONNX runtime format for ultra-fast pre-match scoring
- [ ] Add automated fixture prediction pipeline running T-24h and T-60min automated updates
- [ ] Build interactive dashboard / web interface (Streamlit or FastAPI) for visual match previews

## Someday / maybe
- [ ] Multi-league expansion beyond English Premier League (La Liga, Bundesliga, Serie A, Champions League)
- [ ] Integrate computer-vision derived player tracking / event broadcast coordinates

## Shipped
- [x] Phase 1: Data Collection & Ingestion (1,900 matches, 55,174 player logs across 5 EPL seasons, weather, odds, availability)
- [x] Phase 2: Target Label Creation, Data Quality Fixes, and Comprehensive EDA
- [x] Phase 3: Leak-free Feature Engineering Pipeline (Dynamic Elo, Exposure-weighted per-90s, Schedule adjustments, Expanding role z-scores, Expected XI aggregations)
- [x] Phase 4: Baseline Models & Machine Learning Benchmarking suite with ablation study on 2024/25 holdout test set
- [x] Phase 5 Initial: Modular PyTorch multi-task architectures (`neural_net.py`) and walk-forward validation framework (`train_nn_kfold.py`)
