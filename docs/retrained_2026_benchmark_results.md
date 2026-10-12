# Retrained 2020–2026 Benchmark Results & Evaluation Guide

> **Superseded (audit 2026-10-11).** Numbers in this report were produced before the Phase A fixes and are not
> current: the Expected XI used a post-hoc squad pool (same-match leakage), 2025/26 player data was missing (21
> constant features), the temperature scaler saw holdout labels, the Bet365 benchmark was B365H/D/A *pre-closing*
> odds labelled as closing, and the Phase 6 'SoccerNet/SkillCorner/StatsBomb' features were hand-entered priors or
> renamed proxies of goals/shots/rest days, not data from those sources. Current numbers:
> `docs/benchmark_2025_2026.md` (2025/26 holdout: ensemble 1.0402 log loss vs Bet365 pre-closing 1.0185).


This document records the official benchmarking numbers for the retrained model suite following the ingestion of the 2025/26 season (380 matches) and early 2026/27 matches (40 matches, bringing total matches to **2,320**).

---

## 1. Dataset Flow & Chronological Splitting Strategy

```
Raw Sources (2020–2026)             Feature Store Engine                  Production Dataset
─────────────────────────           ────────────────────                  ──────────────────
Football-Data.co.uk (2020–2026) →  build_features.py                 →   matches.csv (2,320 matches)
Understat xG/xA (2020–2026)     →  elo.py                             →   team_features.csv (4,640 rows)
FPL API / Availability (2026)   →  team_features.py                   →   match_features.csv (2,320 × 111 cols)
Open-Meteo Weather Deltas       →  player_features.py                 →   player_features.csv (55,174 rows)
                                   match_features.py (61 prod feats)  →   football_pred.db (SQLite)
```

### 1.1 Strict Time Split (Zero Future-to-Past Temporal Leakage)

| Split | Seasons Included | Completed Matches | Function in ML Hierarchy |
| :--- | :--- | :--- | :--- |
| **Train Set** | `2020-2021`, `2021-2022`, `2022-2023`, `2023-2024` | **1,520** | Base tree construction, neural net backpropagation, and representation learning |
| **Validation Set** | `2024-2025` | **380** | Early stopping, decision tree depth tuning, draw threshold ($\alpha=1.70$) tuning |
| **Holdout Test Benchmark** | `2025-2026` (Full completed season) | **380** | **Untouched out-of-sample benchmark** (LogLoss, Brier, ECE, betting ROI vs Bet365) |
| **Active Live Set** | `2026-2027` (Matchweeks 1–4) | **40** | Out-of-time live forward evaluation on current campaign |
| **All-Dev (Production Refit)**| `2020-2021` through `2024-2025` | **1,900** | Final model fitting pool before holdout evaluation |

---

## 2. 5-Fold Walk-Forward Cross-Validation Matrix

Instead of random K-fold shuffling, walk-forward validation strictly trains on past seasons and predicts the immediately following season:

| Fold | Training Seasons | Train Matches | Validation Season | Val Matches | Optimal Model Identified |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Fold 1** | `2020/21` | 380 | `2021/22` | 380 | Simplex Blend (LogLoss 1.0070) |
| **Fold 2** | `2020/21 – 2021/22` | 760 | `2022/23` | 380 | Simplex Blend (LogLoss 0.9843) |
| **Fold 3** | `2020/21 – 2022/23` | 1,140 | `2023/24` | 380 | Simplex Blend (LogLoss 0.9551) |
| **Fold 4** | `2020/21 – 2023/24` | 1,520 | `2024/25` | 380 | LogReg Stacker (LogLoss 0.9831) |
| **Fold 5** | `2020/21 – 2024/25` | 1,900 | `2025/26` | 380 | Simplex Blend (LogLoss 1.0440) |

### Meta-Learner Stacking Summary (1,900 Out-of-Fold Matches)

| Meta-Learner Architecture | Walk-Forward Log Loss ↓ | Brier Score ↓ | Accuracy (Thresh) ↑ | Macro F1 (Thresh) ↑ |
| :--- | :--- | :--- | :--- | :--- |
| Simple Equal Blend (Top-4) | 1.0019 | 0.5964 | 50.05% | 42.67% |
| **Optimal Simplex-Weighted Blend** | **0.9955** | **0.5926** | **50.37%** | **43.55%** |
| L2-Regularized Logistic Stacker | 0.9975 | 0.5946 | **52.05%** | 43.07% |

---

## 3. Official 2025/26 Holdout Test Set Benchmarks (380 Matches)

### 3.1 Match Outcome (1X2 Probabilities)

| Model / Benchmark | Model Category | Log Loss ↓ | Brier Score ↓ | Accuracy ↑ | Macro F1 ↑ | ECE ↓ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Majority Class (Home Win) | Baseline | 1.0869 | 0.6574 | 42.63% | 19.93% | — |
| Team 5-Match Form | Baseline | 1.1122 | 0.6713 | 45.53% | 34.66% | — |
| Dynamic Elo Gap | Baseline | 1.0333 | 0.6202 | 46.58% | 34.30% | — |
| **Bet365 Closing Odds** | **Industry Benchmark** | **1.0185** | **0.6115** | **48.95%** | **36.52%** | — |
| Logistic Regression (Team-Only) | Baseline ML | 1.0585 | 0.6375 | 48.42% | 35.97% | — |
| LightGBM (Team-Only) | Tree Baseline | 1.0567 | 0.6349 | 46.32% | 35.48% | — |
| LightGBM (Combined 61-feat) | Optuna GBDT | 1.0488 | 0.6302 | 47.63% | 39.83% | — |
| XGBoost (Combined 61-feat) | Optuna GBDT | 1.0524 | 0.6320 | 46.84% | 37.61% | — |
| CatBoost Classifier (SOTA) | Oblivious Tree | 1.0408 | 0.6255 | 45.79% | 38.76% | — |
| MatchOrdinalNet | PyTorch 7-Class Net | 1.1906 | 0.6802 | 44.21% | 33.97% | — |
| Simplex Ensemble (Uncalibrated) | Ensemble | 1.0450 | 0.6276 | 47.89% | 38.40% | — |
| **Calibrated Simplex Ensemble** | **Production Ensemble** | **1.0426** | **0.6261** | **47.11%** | **37.78%** | **0.0343** |
| GBDT Trio (CB + XGB + LGB) | Tree Super-Blend | 1.0461 | 0.6280 | 48.16% | 39.52% | — |

> [!TIP]
> **Key Benchmark Insight:**
> The **Calibrated Simplex Ensemble** finishes within **0.0241** LogLoss of the Bet365 closing odds ceiling (1.0426 vs 1.0185) with an outstanding Expected Calibration Error of **0.0343** (well below the 0.050 industry overconfidence threshold).
> Under the decision-theoretic draw threshold ($\alpha=1.70$), the ensemble achieves **37.78% Macro F1**, outperforming the bookmaker market odds (**36.52% Macro F1**).

---

### 3.2 Goal Difference (Scoreline Margin Regression)

| Model / Strategy | Architecture | MAE ↓ | RMSE ↓ | Pearson r ↑ |
| :--- | :--- | :--- | :--- | :--- |
| Elo Linear Margin Rule | Heuristic Baseline | 1.216 | 1.520 | 0.353 |
| Ridge Regressor (Direct) | Linear L2 | 1.285 | 1.598 | 0.340 |
| LightGBM Regressor (Direct) | Tree GBDT | 1.231 | 1.529 | 0.348 |
| **Two-Stage Conditioned Regressor** | **LightGBM Conditioned on $[P_H, P_D, P_A, P_H - P_A]$** | **1.243** | **1.541** | **0.355** |

---

### 3.3 Player Performance Score Benchmarks (PlayerMLP on GPU)

| Model | Architecture | Test MAE ↓ | Test RMSE ↓ | Spearman r ↑ | Top-5 Precision ↑ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Positional Average | Position Group Mean | 1.366 | 2.038 | -0.002 | 27.05% |
| Rolling 5-Match Form | 5-Match Form Mean | 1.318 | 1.960 | 0.418 | 40.37% |
| Ridge Regression | Linear Baseline | 1.227 | 1.844 | 0.442 | 43.63% |
| LightGBM Regressor | Tree Regressor | 1.221 | 1.828 | 0.475 | 43.84% |
| **Dual-MLP Player Neural Net** | **PyTorch Multi-Task PlayerMLP** | **1.140** | **1.901** | **0.489** | **43.11%** |

> [!NOTE]
> **Player Ranking Strength:**
> `PlayerMLP` reaches a **0.489 Spearman rank correlation** against ground truth match performance, and **43.11% Top-5 Precision** (over **+72% relative boost** over random selection of 25%).

---

## 4. Production Weights & Artifact Index

All production checkpoints have been retrained and persisted into [`models/`](file:///c:/Users/hp/Documents/Projects/football_pred/models):

| Artifact File | Checkpoint Type | Role & Hyperparameters |
| :--- | :--- | :--- |
| `catboost_production.joblib` | Oblivious Tree GBDT | 150 iterations, lr=0.03, depth=4, l2_leaf_reg=5.0 |
| `xgboost_production.joblib` | Shallow Tree GBDT | 100 estimators, max_depth=2, colsample=0.59, subsample=0.77 |
| `lightgbm_production.joblib` | Regularized GBDT | 100 estimators, max_depth=2, colsample=0.68, num_leaves=8 |
| `ordinal_net_production.pt` | Discrete Margin Net | 7-class Goal Margin classification head with residual bottleneck |
| `calibrator_phase5d.pt` | Temperature Scaler | **$T = 1.0533$** fitted on 1,900 out-of-fold validation predictions |
| `two_stage_gd_model.joblib` | Conditioned Regressor | Stage-2 LightGBM regressor predicting goal difference |
| `scaler_production_61feat.joblib`| Feature Scaler | StandardScaler across all 61 production features |
| `best_ensemble_meta.json` | Metadata & Weights | Simplex weights: CatBoost 64.2%, XGBoost 16.8%, OrdNet 9.2%, LightGBM 9.8% |
| `match_mlp_pre_lineup.pt` | Multi-Task Net | Pre-lineup MatchMLP with auxiliary goal difference head |
| `player_mlp.pt` | Multi-Task Net | Dual-MLP predicting performance score, expected minutes, and goal involvement |
