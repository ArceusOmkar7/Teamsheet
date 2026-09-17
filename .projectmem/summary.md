# projectmem - football_pred

_Last updated: 2026-09-17_

## Project purpose
End-to-end machine learning and deep learning system predicting English Premier League team match outcomes (1X2 probabilities, goal difference) and player performance (minutes, fantasy score, goal involvement) by fusing team context, player availability, and Expected XI lineup aggregations.

## Recent issues
- [DONE] #0001 STALE API BUG: train_match_models.py and train_player_models.py used old 3-tuple load_match_splits unpack — API returns 6 values (X_train, X_val, X_test, targets, features, X_all_dev). Both were silently broken at runtime. [src/models/train_match_models.py] -> FIXED issue #0001: Updated both train_match_models.py and train_player_models.py to unpack all 6 return values from load_match_splits/load_player_splits. Also updated feature_set arg from 'combined' to 'pre_lineup' to match current split modes. [src/models/train_match_models.py] (fixed)

## Decisions
- Dual-level prediction hierarchy combining team-level match outcome probabilities (1X2, goal difference) with individual player-level performance and availability predictions [src/models/]
- Strict chronological time-based splits (Train 2020-2023 [1140 matches], Val 2023/24 [380 matches], Holdout Test 2024/25 [380 matches]) and walk-forward validation with zero temporal leakage [src/models/splits.py]
- Dual-mode feature inference supporting pre-lineup T-24h (Expected XI probability-weighted aggregations) and post-lineup T-60min (Confirmed starting XI aggregations) feature sets [src/features/match_features.py]
- Deterministic canonical entity resolution mapping disparate naming conventions across Football-Data, Understat, and FPL into 3-letter team codes and unified player IDs [src/preprocessing/entity_resolver.py]
- Custom 7-role positional taxonomy (GK, CB, FB_WB, DM, CM, AM_WING, ST_CF) with role-relative expanding z-scores for context-aware player evaluation [src/features/player_features.py]
- Multi-task PyTorch neural architectures (MatchMLP and PlayerMLP) sharing feature representations to simultaneously predict discrete classification and continuous regression targets [src/models/neural_net.py]
- Implement probability calibration module (calibration.py) supporting Temperature Scaling, Isotonic Regression, and Expected Calibration Error (ECE) for multi-class match predictions
- Trained, temperature-calibrated, and persisted production PyTorch neural networks (MatchMLP pre/confirmed and PlayerMLP) to models/ with ECE reduction from 0.2136 to 0.1141
- All source files must have a module-level docstring: one-liner, inputs/outputs, key design decisions, CLI run command. Standard format established across 16 files in src/models/, src/features/, src/preprocessing/. [src/]
- Benchmark doc (docs/benchmark_results.md) and NN diagram doc (docs/nn_diagrams.md) are now the canonical references for Phase 4 evaluation numbers and architecture. deep_learning_architecture_guide.md is the narrative; benchmark_results.md has the tables. [docs/]
- Enhanced evaluate_match_classification to report per-class F1 (Home/Draw/Away) and Draw Recall/Precision to monitor draw underprediction during Phase 5A tuning.
- Adopt post-processing decision threshold scaling (alpha=1.70 for draws) instead of training loss weighting. It achieves 30.5% draw recall (vs 3.7%) and boosts Macro F1 to 47.55% without corrupting probability calibration.
- Retain multi-task auxiliary head for MatchMLP with w_gd=0.25: empirical walk-forward sweep proves joint training with Goal Difference reduces LogLoss (1.1904 -> 1.1710) and increases Macro F1 (42.25% -> 43.87%) compared to single-task outcome classification.
- Regularization mandate for Phase 5B: with expansion into tactical, squad depth, and interaction terms, enforce L1/L2 penalties (reg_alpha, reg_lambda in GBDT; weight_decay in NN), shallow tree depths (max_depth<=3), feature correlation pruning (drop r > 0.85), and dropout (0.2-0.3) to prevent overfitting on 1,140 train matches.
- Retain 9 leak-free Phase 5B features (corners diff, bench quality diff, SOT ratio diff, starter fatigue 14d, fouls diff, set-piece edge, attack dominance ratio, star absence diff, elo x rest) and prune home_venue_fortress (r=0.916 collinearity).
- Enforce GBDT Regularization Mandate (L1 reg_alpha=1.0, L2 reg_lambda=2.0, max_depth=3, colsample=0.70, min_child_samples=25) and NN Dropout 0.25 + Weight Decay 1e-4. Breaks the sub-1.000 Walk-Forward LogLoss barrier (LightGBM: 0.9973, XGBoost: 0.9893).
- Adopt CatBoost and Optuna-tuned XGBoost/LightGBM: CatBoost achieved new state-of-the-art Walk-Forward LogLoss of 0.9841 due to symmetric oblivious tree regularization. Optuna confirmed optimal trees require shallow depth (max_depth=2) and heavy L1/L2 penalties (reg_alpha=3.9, reg_lambda=5.4).
- Adopt Discrete 7-Class Goal Margin classification head for neural network over continuous Huber loss: forces multi-modal margin probability learning and improves Neural Network LogLoss from 1.1492 to 1.1246.
- Optimal simplex-weighted ensemble (CatBoost 77.1%, XGBoost 10.5%, MatchOrdinalNet 8.6%, LightGBM 3.9%) chosen for production: achieves walk-forward SOTA log loss 0.9826 and 2024/25 holdout log loss 0.9861 (within 0.0153 of Bet365 market odds) with ECE 0.0292. [experiments/run_phase5d.py]
- Incorporated Phase 5 findings into core training and inference pipeline: 61-feature matrix in src/features/match_features.py and src/models/splits.py, MatchOrdinalNet in src/models/neural_net.py, ProductionEnsemble in src/models/ensemble.py, upgraded train_match_models.py, evaluate.py, and predict_fixture.py.

## Notes
- gotcha: on Windows, pjm CLI commands emitting unicode symbols require PYTHONIOENCODING=utf-8 in PowerShell to prevent cp1252 charmap UnicodeEncodeError [cli]
- Added 42 new tests (test_baselines.py: 18 tests, test_splits.py: 19 tests, test_neural_net.py: +5 tests). Total suite is now 60 tests, all green. test_baselines covers probability validity + Elo directionality. test_splits covers 6-value API + walk-forward fold isolation. [tests/]
- New feature: feat: add project memory visualization dashboard and frontend design skill files [.agents/skills/frontend-design/LICENSE.txt]
- gotcha: training-time class weighting degrades LogLoss (1.0189 -> 1.0471 on LightGBM) and drops overall accuracy by ~4-5%, because draws in football are genuinely low-frequency and low-confidence events; post-hoc threshold rebalancing is strictly superior for preservation of fair odds.
- clarification on class weights vs decision boundaries: training class weights act as arbitrary magic numbers that warp the posterior P(y|x) and ruin calibration; pure probabilities are kept unweighted for betting EV, while decision threshold alpha is a decision-theoretic threshold tuned strictly on validation folds to maximize Macro F1.
- lesson: adding 9 tactical & depth features without regularization caused tree overfitting (Macro F1 dropped 46.09% -> 44.93%); adding strict L1/L2 penalties and shallow depth (3) boosted Macro F1 to 47.12% and accuracy to 51.58%, confirming the regularization mandate.
- gotcha: Dense Tabular ResNet skip connections suffer from logit variance inflation on small N=1,140 tabular datasets, degrading LogLoss to 1.3810 despite acceptable accuracy (48.60%); standard modular MLP with LayerNorm is vastly superior for probability calibration.
- lesson: Conditioning continuous goal difference regressors on stage-1 match outcome probabilities degrades MAE (1.395 -> 1.426 in LightGBM, 1.446 -> 1.509 in Ridge) due to multicollinearity and compounding prediction variance. Direct prediction from features is superior. [experiments/run_phase5d.py]
- lesson: Neural network outputs (MatchOrdinalNet) provide valuable orthogonal residual signal to decision trees: despite higher individual log loss (1.138 vs 0.984), it captured an 8.6% simplex weight, breaking the ensemble walk-forward log loss down to 0.9826. [experiments/run_phase5d.py]
- Phase 5 core pipeline integration verified with 68 passing tests.

## Key files
- `.gitignore`
- `PLAN.md`
- `data/processed/availability.csv`
- `data/processed/football_pred.db`
- `data/processed/lineups.csv`
- `data/processed/match_labels.csv`
- `data/processed/matches.csv`
- `data/processed/odds.csv`
- `data/processed/player_labels.csv`
- `data/processed/player_match_stats.csv`
- `data/processed/players.csv`
- `data/processed/teams.csv`
- `data/raw/availability/fpl_availability_raw.csv`
- `data/raw/availability/fpl_bootstrap_raw.json`
- `data/raw/availability/fpl_player_fixture_history_raw.csv`
- `data/raw/availability/fpl_player_season_history_raw.csv`
- `data/raw/availability/fpl_players_raw.csv`
- `data/raw/availability/fpl_teams_raw.csv`
- `data/raw/football_data/E0_2021.csv`
- `data/raw/football_data/E0_2122.csv`

## Open questions
- None logged yet.
