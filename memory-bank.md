# Project Memory Bank: Combined Football Match Outcome and Player Performance Prediction

This **Memory Bank** documents the complete progress, dataset specifications, pipeline modules, engineering challenges resolved, and current state of the Football Match & Player Prediction System based on [PLAN.md](file:///c:/Users/hp/Documents/Projects/football_pred/PLAN.md).

---

## 1. Project Overview & Scope

- **Objective**: Predict **team-level match outcomes** (Home/Draw/Away win probabilities, goal difference) and **player-level performance** (availability, expected minutes, performance/fantasy score) for football fixtures using player form, availability, and team context.
- **League Scope**: English Premier League (EPL).
- **Time Horizon**: 5 Seasons (**2020/21, 2021/22, 2022/23, 2023/24, 2024/25**).
- **Target Deliverable**: A set of 9 clean, schema-aligned CSV tables and an indexed SQLite database (`football_pred.db`) in `data/processed/` ready for feature engineering and machine learning.

---

## 2. What We Accomplished (Phase 1: Data Collection & Ingestion)

### 2.1 Datasets Ingested (`data/raw/`)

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

All raw datasets were cleaned, entity-mapped, and compiled into the 9 target relational tables in `data/processed/` and exported to `football_pred.db` (10.32 MB SQLite database):

| Table Name | Row Count | Primary Columns & Description | Storage Path |
|---|---|---|---|
| `teams.csv` | **27** | `team_id`, `team_name`, `stadium`, `squad_market_value` (aggregated player costs), `league`, `country` | [teams.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/teams.csv) |
| `matches.csv` | **1,900** | `match_id`, `season`, `matchweek` (1-38), `date`, `home_team_id`, `away_team_id`, `home_goals`, `away_goals`, `home_xg`, `away_xg`, `weather_temp_c`, `weather_rain`, `weather_wind_kmh`, `venue` (100% complete) | [matches.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/matches.csv) |
| `odds.csv` | **1,900** | `match_id`, `bookmaker`, `home_odds`, `draw_odds`, `away_odds`, `implied_home_prob`, `implied_draw_prob`, `implied_away_prob` | [odds.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/odds.csv) |
| `players.csv` | **577** | `player_id`, `player_name`, `primary_position` (GK, DEF, MID, FWD), `detailed_position`, `market_value`, `current_team_id`, `date_of_birth`, `age`, `height_cm`, `preferred_foot` (413 Right, 163 Left, 1 Both), `set_piece_role` | [players.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/players.csv) |
| `availability.csv` | **577** | `player_id`, `date`, `status` (fit/injured/suspended/doubtful), `injury_type`, `suspension_risk` | [availability.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/availability.csv) |
| `player_match_stats.csv` | **55,174** | `player_match_id`, `match_id`, `player_id`, `team_id`, `opponent_team_id` (100% filled), `position`, `minutes_played`, `starts`, `goals`, `assists`, `xg`, `xa`, `shots`, `key_passes`, `yellow_cards`, `red_cards`, `performance_score` | [player_match_stats.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/player_match_stats.csv) |
| `lineups.csv` | **55,174** | `match_id`, `player_id`, `team_id`, `is_starter`, `is_bench`, `formation_slot` | [lineups.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/lineups.csv) |
| `player_labels.csv` | **55,174** | `match_id`, `player_id`, `plays_label`, `minutes_label`, `performance_label`, `goal_involvement_label`, `high_performance_label` | [player_labels.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/player_labels.csv) |
| `match_labels.csv` | **1,900** | `match_id`, `result_label` (H/D/A), `goal_difference_label`, `total_goals_label`, `over_2_5_label` | [match_labels.csv](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/match_labels.csv) |
| **SQLite DB** | **10.32 MB** | `football_pred.db` containing indexed relational tables | [football_pred.db](file:///c:/Users/hp/Documents/Projects/football_pred/data/processed/football_pred.db) |

---

### 2.3 Exploratory Data Analysis (EDA) & Insights (`notebooks/`)

A production-ready Jupyter Notebook was constructed and executed: [eda_comprehensive.ipynb](file:///c:/Users/hp/Documents/Projects/football_pred/notebooks/eda_comprehensive.ipynb).

Key Empirical Findings:
1. **Match Outcome Baseline**: Home win **43.21%**, Away win **34.00%**, Draw **22.79%**. Average goals per match: **2.92** (**55.58%** Over 2.5 goals).
2. **xG Calibration**: Home xG vs Goals ($r = 0.635$), Away xG vs Goals ($r = 0.643$). Pre-match xG difference (`home_xg - away_xg`) correlates strongly ($r = 0.686$) with match goal difference.
3. **Player Appearances & Scores**: **75.76%** starters vs **24.24%** substitutes. Average performance score: **2.23** (std: 2.07).
4. **Physical Attributes**: Player heights average **183.9 cm** (min 170cm, max 201cm). Preferred foot distribution: **71.58% Right** (413), **28.25% Left** (163), **0.17% Both** (1).
5. **Market Odds**: Bet365 implied probabilities closely track actual match outcomes, confirming odds as a strong baseline benchmark.

---

## 3. Engineering Code Base Created (`src/`)

- [config.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/utils/config.py): Base project paths, target league definitions, season codes, and EPL stadium coordinates.
- [football_data_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/football_data_fetcher.py): Automated download & parsing module for Football-Data.co.uk fixtures and betting odds.
- [weather_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/weather_fetcher.py): Open-Meteo bulk historical weather query module with rate-limiting retries.
- [availability_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/availability_fetcher.py): Premier League FPL API ingestion module for player profiles, injury status, and multi-season history.
- [fbref_understat_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/fbref_understat_fetcher.py): Advanced stats fetcher using `soccerdata` for Understat and FBref.
- [match_logs_fetcher.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/data_collection/match_logs_fetcher.py): Ingestion script for 55,174 match-by-match player logs.
- [entity_resolver.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/preprocessing/entity_resolver.py): Entity resolution engine mapping team names (`"Man United"`, `"Manchester Utd"`, `"MUN"`) and player names across sources using fuzzy string matching (`rapidfuzz`).
- [build_schema.py](file:///c:/Users/hp/Documents/Projects/football_pred/src/preprocessing/build_schema.py): Relational database builder & CSV exporter. Calculates custom player performance scores based on the formula in Section 5 of [PLAN.md](file:///c:/Users/hp/Documents/Projects/football_pred/PLAN.md).
- [eda_comprehensive.ipynb](file:///c:/Users/hp/Documents/Projects/football_pred/notebooks/eda_comprehensive.ipynb): Comprehensive 5-section Exploratory Data Analysis notebook with full visual plots, correlations, and feature engineering recommendations.

---

## 4. Problems Faced & Solutions Applied

### Problem 1: Entity Resolution & Name Mismatches
- **Challenge**: Different data providers use different naming conventions (e.g. Football-Data `"Nott'm Forest"`, Understat `"Nottingham Forest"`, FPL integer team IDs).
- **Solution**: Developed `src/preprocessing/entity_resolver.py` establishing canonical 3-letter team codes (`ARS`, `MCI`, `MUN`, `NFO`, etc.) and fuzzy matching routines for player names across sources.

### Problem 2: Open-Meteo API Rate Limiting (HTTP 429)
- **Challenge**: Querying Open-Meteo API for 1,900 individual matches in rapid succession triggered HTTP 429 rate limit errors.
- **Solution**: Optimized `weather_fetcher.py` to query date ranges per stadium (reducing 1,900 API calls down to 27 bulk queries) and added polite delay loops (`time.sleep(1.0)`) with retry backoffs.

### Problem 3: Understat Dynamic Web Scraping Changes
- **Challenge**: Understat updated page rendering from inline `rostersData` script tags to AJAX calls, causing direct regex parsing to return empty outputs.
- **Solution**: Utilized `soccerdata.Understat` integration, which handles Understat session tokens and extracted all 55,174 player match logs cleanly.

### Problem 4: Missing xG, Matchweek, and Set-Piece Data Points
- **Challenge**: Initial schema setup had `NaN` placeholders for `home_xg`, `away_xg`, `matchweek`, `squad_market_value`, and `set_piece_role`.
- **Solution**: Re-engineered `build_schema.py` to merge Understat match xG (100% fill rate for 1,900 matches), calculate matchweeks dynamically (1 to 38), aggregate team market values from player prices, and extract penalty/corner/free-kick taker roles from FPL order data.

### Problem 5: Missing Opponent Team IDs in Player Match Logs
- **Challenge**: `player_match_stats` had 100% null values for `opponent_team_id` due to `match_id` format mismatches (`M_<game_id>` vs `YYYY_HOME_VS_AWAY`).
- **Solution**: Created `scratch/apply_data_fixes.py` which bridged `player_match_stats` to `understat_matches_raw.csv` via `game_id`, filling all 55,174 `opponent_team_id` records cleanly.

### Problem 6: Missing Physical Attributes & Demographics (`height_cm`, `preferred_foot`, `date_of_birth`, `age`)
- **Challenge**: Player metadata table had 100% null values for physical and demographic columns.
- **Solution**: Built multi-threaded scrapers (`scratch/bulk_enrich_players_v2.py` and `scratch/fix_preferred_foot.py`) combining Wikipedia API infoboxes, text prose, FPL raw birth dates, and positional medians. Achieved **100% fill rate** for `height_cm` and `preferred_foot` (163 Left, 413 Right, 1 Both) and 97.1% for `date_of_birth` and `age`.

---

## 5. Current Project Status & Next Steps

- **Completed Phases**:
  - **Phase 1**: Data Collection & Ingestion (1,900 matches, 55,174 player logs, weather, odds, availability).
  - **Phase 2**: Target Label Creation, Data Quality Fixes, and Comprehensive EDA ([eda_comprehensive.ipynb](file:///c:/Users/hp/Documents/Projects/football_pred/notebooks/eda_comprehensive.ipynb)).
- **Next Phase**: **Phase 3 (Feature Engineering)**.
  - Compute pre-match rolling player features (minutes, goals, assists, xG, xA, key passes, performance scores over last 1/3/5 matches).
  - Compute team form features (Elo ratings, points last 5, xG for/against last 5, rest days, fixture congestion).
  - Compute aggregated Expected XI strength features (`team_attack_score`, `team_defense_score`, set-piece threat).

