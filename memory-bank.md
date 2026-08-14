# Project Memory Bank: Combined Football Match Outcome and Player Performance Prediction

This **Memory Bank** documents the complete progress, dataset specifications, pipeline modules, engineering challenges resolved, and current state of the Football Match & Player Prediction System based on [PLAN.md](file:///c:/Users/hp/Documents/Projects/football_pred/PLAN.md).

---

## 1. Project Overview & Scope

- **Objective**: Predict **team-level match outcomes** (Home/Draw/Away win probabilities, goal difference) and **player-level performance** (availability, expected minutes, performance/fantasy score) for football fixtures using player form, availability, and team context.
- **League Scope**: English Premier League (EPL).
- **Time Horizon**: 5 Seasons (**2020/21, 2021/22, 2022/23, 2023/24, 2024/25**).
- **Target Deliverable**: A set of 12 clean, schema-aligned CSV tables and an indexed SQLite database (`football_pred.db`) in `data/processed/` ready for baseline and advanced machine learning modeling.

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

### 2.3 Phase 3 Feature Engineering Pipeline Built (`src/features/`)

1. **Dynamic Elo Rating Engine** ([elo.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/elo.py)):
   - Evaluates pre-match Elo for all 1,900 matches chronologically.
   - Base Elo = 1500, Promoted Clubs = 1420, Home Advantage = +65 Elo, K-factor = 20 with multi-goal margin multiplier and 15% season transition mean reversion.
2. **Pre-Match Team Features** ([team_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/team_features.py)):
   - Strictly lagged rolling 5-match form (points, xG, goals, shots, clean sheets).
   - Home/Away venue splits, rest days, and fixture congestion (matches in last 7 and 14 days).
   - Bayesian shrinkage cold-start policy for Matchweeks 1–4.
3. **Context-Aware Player Features** ([player_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/player_features.py)):
   - **7-Role Taxonomy**: `GK`, `CB`, `FB_WB`, `DM`, `CM`, `AM_WING`, `ST_CF` with modal starting role resolution for substitutes.
   - **Exposure-Weighted Per-90s**: Weighted metrics with exponential recency decay ($w = [0.10, 0.15, 0.20, 0.25, 0.30]$).
   - **Schedule-Adjusted Form**: Scaled by opponent defensive vulnerability ($\text{Opponent xGA} / 1.40$).
   - **Leak-Free Expanding Role Z-Scores**: Computed strictly on expanding historical role distributions prior to match date $T$.
   - **Matchup Context**: Opponent Elo, opponent xGA, venue home/away advantage, and fatigue metrics.
4. **Match-Level Lineup Aggregations & Clash Ratios** ([match_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/match_features.py)):
   - Aggregates starting lineup form into `home_attack_score`, `away_defense_score`, `creativity_score`, and `set_piece_score`.
   - Computes non-linear clash ratios (`attack_vs_defense_ratio_home/away`, `attack_vs_defense_home/away_edge`).
   - Merges benchmark odds and ground truth labels.
5. **Orchestrator Pipeline** ([build_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/build_features.py)):
   - Executes end-to-end generation in ~25 seconds and indexes SQLite database.
6. **Automated Anti-Leakage Test Suite** ([test_feature_leakage.py](file:///c:/Users/hp/Documents/Projects/football_pred/tests/test_feature_leakage.py)):
   - Automated pytest suite verifying zero lookahead bias, 100% role coverage, zero nulls in critical features, and Elo bounds. (100% tests passing).

---

## 3. Engineering Code Base (`src/`)

- [config.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/utils/config.py): Base paths, team definitions, stadium coordinates.
- [football_data_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/football_data_fetcher.py): Football-Data download and parser.
- [weather_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/weather_fetcher.py): Open-Meteo historical weather fetcher.
- [availability_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/availability_fetcher.py): FPL API ingestion module.
- [fbref_understat_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/fbref_understat_fetcher.py): Soccerdata scraper.
- [match_logs_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/match_logs_fetcher.py): 55,174 player match logs.
- [entity_resolver.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/preprocessing/entity_resolver.py): Entity resolution engine mapping canonical team codes and fuzzy player matching.
- [build_schema.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/preprocessing/build_schema.py): Relational schema assembler.
- [elo.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/elo.py): Dynamic Elo rating engine.
- [team_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/team_features.py): Pre-match team rolling form & congestion.
- [player_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/player_features.py): Exposure-weighted, schedule-adjusted player features.
- [match_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/match_features.py): Position-weighted lineup aggregations & match matrix.
- [build_features.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/features/build_features.py): Master feature pipeline orchestrator.
- [eda_comprehensive.ipynb](file:///c:/Users/hp/Documents/Projects/football_pred/notebooks/eda_comprehensive.ipynb): Exploratory Data Analysis notebook.
- [test_feature_leakage.py](file:///c:/Users/hp/Documents/Projects/football_pred/tests/test_feature_leakage.py): Anti-leakage and feature integrity pytest suite.

---

## 4. Current Status & Next Steps

- **Completed Phases**:
  - **Phase 1**: Data Collection & Ingestion (1,900 matches, 55,174 player logs, weather, odds, availability).
  - **Phase 2**: Target Label Creation, Data Quality Fixes, and Comprehensive EDA.
  - **Phase 3**: Feature Engineering Pipeline (Dynamic Elo, Exposure-weighted per-90s, Schedule adjustments, Leak-free expanding role z-scores, Expected XI aggregations, and automated anti-leakage test suite).
- **Next Phase**: **Phase 4 (Baseline Models & Machine Learning Benchmarking)**:
  - Time-based splitting setup:
    - **Train Set**: Seasons 2020/21 – 2022/23 (1,140 matches, 33,104 player logs)
    - **Validation Set**: Season 2023/24 (380 matches, 11,035 player logs)
    - **Test Set**: Season 2024/25 (380 matches, 11,035 player logs)
  - Train Match Baselines: Majority Home Win, Form Baseline, Elo Baseline, Bookmaker Benchmark.
  - Train Player Baselines: Positional Average, Last Match Baseline, Rolling Average Baseline.
  - Train First Machine Learning Models: LightGBM / XGBoost for Match Outcome (Log Loss, Brier Score, Accuracy) and Player Performance (MAE, RMSE, Spearman rank correlation).
