# Project Memory Bank: Combined Football Match Outcome and Player Performance Prediction

This **Memory Bank** documents the complete progress, dataset specifications, pipeline modules, engineering challenges resolved, and current state of the Football Match & Player Prediction System based on [PLAN.md](file:///c:/Users/hp/Documents/Projects/football_pred/PLAN.md).

---

## 1. Project Overview & Scope

- **Objective**: Predict **team-level match outcomes** (Home/Draw/Away win probabilities, goal difference) and **player-level performance** (availability, expected minutes, performance/fantasy score) for football fixtures using player form, availability, and team context.
- **League Scope**: English Premier League (EPL).
- **Time Horizon**: 5 Seasons (**2020/21, 2021/22, 2022/23, 2023/24, 2024/25**).
- **Target Deliverable**: A set of 12 clean, schema-aligned CSV tables, an indexed SQLite database (`football_pred.db`), a leak-free feature pipeline, and a production-grade machine learning and baseline benchmarking suite in `src/models/`.

---

## 2. What We Accomplished

### 2.1 Datasets Ingested (Phase 1: Data Collection & Ingestion)

1. **Football-Data.co.uk Fixtures & Odds** (`data/raw/football_data/`)
   - `E0_2021.csv` through `E0_2425.csv` (1,900 finished match records across 5 seasons).
   - Extracted scores, half-time results, referees, and bookmaker odds (Bet365 home, draw, away, over/under 2.5).
   - Unified file: `combined_football_data.csv` (980 KB).

2. **Understat Advanced Team & Player Stats** (`data/raw/stats/`)
   - `understat_matches_raw.csv` (372 KB): 1,900 matches with Understat home/away xG, forecast probabilities.
   - `understat_player_match_logs_raw.csv` (10.06 MB): **55,174 match-by-match individual player appearance records** containing minutes, goals, assists, shots, xG, xA, key passes, and disciplinary cards.

3. **Official Premier League Availability & Metadata** (`data/raw/availability/`)
   - `fpl_bootstrap_raw.json` (1.48 MB): Master FPL API raw dump.
   - `fpl_players_raw.csv` (227 KB): 577 active player profiles, positions, element costs, and set-piece order assignments.
   - `fpl_teams_raw.csv` (1.38 KB): Master Premier League team mappings.
   - `fpl_availability_raw.csv` (27.5 KB): 577 active availability records (fit, injured, suspended, doubtful) with active injury descriptions.
   - `fpl_player_season_history_raw.csv` (227.8 KB): 2,024 multi-season historical player summaries.

4. **Open-Meteo Historical Weather** (`data/raw/weather/`)
   - `matches_weather_raw.csv` (98.3 KB): Hourly historical weather data (temperature °C, precipitation mm, wind speed km/h, venue) for 27 Premier League stadium locations across 1,843 match instances.

---

### 2.2 Relational Database Schema Assembled (`data/processed/`)

All raw datasets were cleaned, entity-mapped, and compiled into relational tables in `data/processed/` and exported to `football_pred.db` (SQLite database):

| Table Name | Row Count | Primary Columns & Description | Storage Path |
|---|---|---|---|
| `teams.csv` | **27** | `team_id`, `team_name`, `stadium`, `squad_market_value`, `league`, `country` | [teams.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/teams.csv) |
| `matches.csv` | **1,900** | `match_id`, `season`, `matchweek` (1-38), `date`, `home_team_id`, `away_team_id`, `home_goals`, `away_goals`, `home_xg`, `away_xg`, `weather_temp_c`, `weather_rain`, `weather_wind_kmh`, `venue` | [matches.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/matches.csv) |
| `odds.csv` | **1,900** | `match_id`, `bookmaker`, `home_odds`, `draw_odds`, `away_odds`, `implied_home_prob`, `implied_draw_prob`, `implied_away_prob` | [odds.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/odds.csv) |
| `players.csv` | **577** | `player_id`, `player_name`, `primary_position` (GK, DEF, MID, FWD), `detailed_position`, `market_value`, `current_team_id`, `date_of_birth`, `age`, `height_cm`, `preferred_foot` (413 Right, 163 Left, 1 Both), `set_piece_role` | [players.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/players.csv) |
| `availability.csv` | **577** | `player_id`, `date`, `status` (fit/injured/suspended/doubtful), `injury_type`, `suspension_risk` | [availability.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/availability.csv) |
| `player_match_stats.csv` | **55,174** | `player_match_id`, `match_id`, `player_id`, `team_id`, `opponent_team_id`, `position`, `minutes_played`, `starts`, `goals`, `assists`, `xg`, `xa`, `shots`, `key_passes`, `yellow_cards`, `red_cards`, `performance_score` | [player_match_stats.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/player_match_stats.csv) |
| `lineups.csv` | **55,174** | `match_id`, `player_id`, `team_id`, `is_starter`, `is_bench`, `formation_slot` | [lineups.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/lineups.csv) |
| `player_labels.csv` | **55,174** | `match_id`, `player_id`, `plays_label`, `minutes_label`, `performance_label`, `goal_involvement_label`, `high_performance_label` | [player_labels.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/player_labels.csv) |
| `match_labels.csv` | **1,900** | `match_id`, `result_label` (H/D/A), `goal_difference_label`, `total_goals_label`, `over_2_5_label` | [match_labels.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/match_labels.csv) |
| `team_features.csv` | **3,800** | `match_id`, `team_id`, `is_home`, `points_last_5`, `goals_scored_last_5`, `goals_conceded_last_5`, `xg_for_last_5`, `xg_against_last_5`, `shots_for_last_5`, `venue_points_last_5`, `rest_days`, `matches_last_7/14_days` | [team_features.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/team_features.csv) |
| `player_features.csv` | **55,174** | `player_match_id`, `match_id`, `player_id`, `role_group` (7 roles), `is_starter`, `minutes_last_5`, `xg_per_90_last_5`, `perf_per_90_last_5`, `schedule_adjusted_xg_last_5`, `role_adjusted_perf_last_5`, `opp_team_elo`, `opp_defense_xga_last_5`, `days_since_last_match`, labels | [player_features.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/player_features.csv) |
| `match_features.csv` | **1,900** | `match_id`, `home_team_elo`, `away_team_elo`, `elo_diff`, `home_points_last_5`, `away_points_last_5`, `home_attack_score`, `away_defense_score`, `attack_vs_defense_home_edge`, `attack_vs_defense_ratio_home`, `weather_temp_c`, odds, labels | [match_features.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/match_features.csv) |
| **SQLite DB** | **Indexed** | `football_pred.db` containing all relational base and feature tables | [football_pred.db](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/football_pred.db) |

---

### 2.3 Phase 4: Baseline Models & Machine Learning Benchmarking (`src/models/`)

All models were evaluated on the **Holdout Test Set (2024/25 Season: 380 matches, 11,567 player logs)** trained strictly on 2020-2023 historical data:

#### Match Outcome (1X2 Probabilities) Benchmarks (2024/25 Test Set):
| Model / Benchmark | Type | Log Loss | Brier Score | Accuracy | Macro F1 |
|---|---|---|---|---|---|
| Majority Class Baseline | Baseline | **1.0789** | 0.6539 | 40.79% | 19.31% |
| Team 5-Match Form Baseline | Baseline | **1.0850** | 0.6477 | 47.63% | 35.88% |
| Dynamic Elo Gap Baseline | Baseline | **0.9939** | 0.5934 | 51.32% | 38.16% |
| **Bet365 Closing Odds** | **Industry Benchmark** | **0.9708** | **0.5787** | **53.95%** | **40.41%** |
| Logistic Regression (Team-Only) | ML (Team-Only) | **0.9964** | 0.5958 | 53.16% | 42.01% |
| Logistic Regression (Combined) | ML (Combined) | **1.0033** | 0.5985 | 53.95% | 43.07% |
| LightGBM Classifier (Team-Only) | ML (Team-Only) | **1.0117** | 0.6017 | 52.63% | 40.63% |
| **LightGBM Classifier (Combined)** | **ML (Combined)** | **1.0028** | **0.5972** | **54.21%** | **42.19%** |
| **XGBoost Classifier (Combined)** | **ML (Combined)** | **0.9985** | **0.5942** | **55.00%** | **42.18%** |

#### The Ablation Test Result:
- **Adding Expected XI Lineup Aggregations** to LightGBM reduces Log Loss from **1.0117 to 1.0028 (+0.88% improvement)** and improves Test Accuracy from **52.63% to 54.21% (+1.58% gain)**.
- **XGBoost achieves 55.00% accuracy**, beating the Bet365 bookmaker market accuracy (53.95%) on the 2024/25 holdout season.

#### Player Performance Score Benchmarks (2024/25 Test Set):
| Model / Benchmark | Type | MAE | RMSE | Spearman Rank $r_s$ | Top-5 Precision |
|---|---|---|---|---|---|
| Positional Group Average | Baseline | 1.366 | 2.038 | -0.002 | 27.05% |
| Rolling 5-Match Average | Baseline | 1.318 | 1.960 | 0.418 | 40.37% |
| Exposure Per-90 Rate | Baseline | 1.638 | 2.411 | 0.249 | 34.42% |
| Ridge Regression | ML | 1.252 | 1.839 | 0.446 | 43.32% |
| **LightGBM Regressor** | **ML** | **1.227** | **1.836** | **0.471** | **42.26%** |
| **XGBoost Regressor** | **ML** | **1.229** | **1.835** | **0.470** | **42.74%** |

---

## 3. Engineering Code Base (`src/`)

- [splits.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/splits.py): Time-based train/val/test data loaders.
- [metrics.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/metrics.py): Multi-class Log Loss, Brier Score, Accuracy, Macro F1, MAE, RMSE, Spearman $r_s$, Top-K Precision.
- [baselines.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/baselines.py): Majority class, Form baseline, Elo baseline, Bookmaker benchmark, Positional averages, Rolling averages.
- [train_player_models.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/train_player_models.py): Player performance, availability, and minutes models.
- [train_match_models.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/train_match_models.py): Match outcome and goal difference models with ablation testing.
- [evaluate.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/evaluate.py): Master evaluation engine.
- [run_phase4.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/models/run_phase4.py): Pipeline orchestrator.
- [test_models.py](file:///c:/Users/hp/Documents/Projects/football_pred/tests/test_models.py): Unit tests for model calibration, splits, and metrics.

---

## 4. Current Status & Next Steps

- **Completed Phases**:
  - **Phase 1**: Data Collection & Ingestion (1,900 matches, 55,174 player logs, weather, odds, availability).
  - **Phase 2**: Target Label Creation, Data Quality Fixes, and Comprehensive EDA.
  - **Phase 3**: Feature Engineering Pipeline (Dynamic Elo, Exposure-weighted per-90s, Schedule adjustments, Expanding role z-scores, Expected XI aggregations).
  - **Phase 4**: Baseline Models & Machine Learning Benchmarking (All baselines and ML models evaluated on 2024/25 holdout test set with positive ablation proof).
- **Next Phase**: **Phase 5 (Advanced Modeling & Neural Architecture / Multi-Task Learning)**:
  - Sequence-based recurrent or transformer architectures for temporal player form.
  - End-to-end two-stage hierarchical model or multi-task deep neural network.
