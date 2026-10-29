# Football Match & Player Prediction System: Complete Data Dictionary

This document provides a comprehensive, column-by-column reference for all **12 relational tables** stored in `data/processed/` and the SQLite database `data/processed/football_pred.db`.

---

## 1. Database Architecture & Table Overview

```
Raw Data Sources                  Processed Relational Schema               Engineered ML Features
================                  ===========================               ======================
Football-Data.co.uk ---------->   teams (27 rows)                    -----> team_features (3,800 rows)
Understat Match/Player Logs -->   matches (1,900 rows)               -----> player_features (55,174 rows)
Official FPL API ------------->   odds (1,900 rows)                  -----> match_features (1,900 rows)
Open-Meteo Weather ----------->   players (577 rows)
Wikipedia Demographics ------->   availability (577 rows)
                                  lineups (55,174 rows)
                                  player_match_stats (55,174 rows)
                                  match_labels (1,900 rows)
                                  player_labels (55,174 rows)
```

---

## 2. Base Entity & Master Tables

### 2.1 `teams` (27 rows)
*Master registry of English Premier League clubs that competed across the 5 seasons (2020/21 – 2024/25).*

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `team_id` | `VARCHAR(3)` | Canonical Mapping | 3-letter uppercase canonical code (`ARS`, `MCI`, `LIV`, etc.) | Primary Key uniquely identifying the football club. |
| `team_name` | `VARCHAR(64)` | Football-Data / FPL | Full official club name | Complete official name of the club (e.g., `"Arsenal"`, `"Manchester City"`). |
| `league` | `VARCHAR(32)` | Domain Static | Static string | Competition tier (`"Premier League"`). |
| `country` | `VARCHAR(32)` | Domain Static | Static string | Host nation (`"England"`). |
| `stadium` | `VARCHAR(64)` | Geolocation DB | Mapped from club home venue | Official home stadium name (e.g., `"Emirates Stadium"`, `"Anfield"`). |
| `squad_market_value`| `FLOAT` | FPL Player Prices | `SUM(now_cost / 10)` across active squad | Aggregated squad market valuation proxy in £ millions. |
| `squad_depth_score` | `FLOAT` | Optional Pipeline | Reserved placeholder | Squad depth index. |

---

### 2.2 `matches` (1,900 rows)
*Fixture-level record for all 1,900 Premier League matches across 5 complete seasons (380 matches/season).*

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Canonical Format | `{Season_Start}_{HomeTeam}_VS_{AwayTeam}` | Primary Key (e.g., `2020_FUL_VS_ARS`). |
| `season` | `VARCHAR(9)` | Football-Data | Formatted season string | EPL Season period (e.g., `2020-2021` to `2024-2025`). |
| `competition` | `VARCHAR(32)` | Domain Static | Static string | League name (`"Premier League"`). |
| `matchweek` | `INT` | Chronological Grouping | Derived from date chunks (1–38) | Season matchweek number (1 to 38). |
| `date` | `DATE` | Football-Data | `YYYY-MM-DD` string | Kickoff date in UTC. |
| `kickoff_time` | `TIME` | Football-Data | `HH:MM` string | Kickoff time (local UK time). |
| `home_team_id` | `VARCHAR(3)` | Entity Resolver | Canonical 3-letter team ID | Foreign key to `teams.team_id` for the home club. |
| `away_team_id` | `VARCHAR(3)` | Entity Resolver | Canonical 3-letter team ID | Foreign key to `teams.team_id` for the away club. |
| `venue` | `VARCHAR(64)` | Open-Meteo / EPL DB | Stadium mapping of home club | Match stadium venue. |
| `home_goals` | `INT` | Football-Data | Final full-time home goals (`FTHG`) | Full-time goals scored by the home team. |
| `away_goals` | `INT` | Football-Data | Final full-time away goals (`FTAG`) | Full-time goals scored by the away team. |
| `home_xg` | `FLOAT` | Understat | Shot-level expected goals model | Total expected goals (xG) created by the home team. |
| `away_xg` | `FLOAT` | Understat | Shot-level expected goals model | Total expected goals (xG) created by the away team. |
| `referee` | `VARCHAR(64)` | Football-Data | Official match report | Appointed match referee. |
| `attendance` | `INT` | Optional Source | Match report | Official match attendance (optional). |
| `weather_temp_c` | `FLOAT` | Open-Meteo API | Hourly venue temperature at kickoff | Ground temperature in degrees Celsius (°C). |
| `weather_rain` | `FLOAT` | Open-Meteo API | Hourly venue precipitation | Hourly precipitation in millimeters (mm). |
| `weather_wind_kmh`| `FLOAT` | Open-Meteo API | Hourly venue wind speed | Wind velocity in kilometers per hour (km/h). |
| `status` | `VARCHAR(16)` | Status Checker | `"Finished"` if goals exist | Match status indicator. |

---

### 2.3 `players` (577 rows)
*Master profiles for active Premier League players, enriched with physical traits and set-piece roles.*

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `player_id` | `VARCHAR(16)` | Official FPL API | `FPL_{id}` identifier | Master Player identifier. |
| `player_name` | `VARCHAR(64)` | Official FPL API | Full legal name | Player's complete registered name. |
| `date_of_birth` | `DATE` | Wikipedia / FPL | Extracted birth date | Date of birth (`YYYY-MM-DD`). |
| `age` | `FLOAT` | Derived | Calculated from DOB to reference date | Player age in years. |
| `height_cm` | `FLOAT` | Wikipedia Scraper | Extracted infobox height (median fallback) | Player height in centimeters (average 183.9 cm). |
| `primary_position` | `VARCHAR(8)` | FPL Element Type | `GK`, `DEF`, `MID`, `FWD` | General position grouping. |
| `detailed_position`| `VARCHAR(16)` | Understat / FPL | Specific role (`CB`, `LB`, `CM`, `ST`) | Granular positional role. |
| `preferred_foot` | `VARCHAR(8)` | Wikipedia / Transfermarkt | `"Right"`, `"Left"`, `"Both"` | Dominant kicking foot (413 Right, 163 Left, 1 Both). |
| `current_team_id`| `VARCHAR(3)` | Entity Resolver | Foreign key to `teams.team_id` | Current registered Premier League club. |
| `market_value` | `FLOAT` | Official FPL API | `now_cost / 10.0` in £ millions | Official fantasy cost / market price proxy. |
| `is_captain` | `BOOLEAN` | Squad Roster | 1 if team captain, else 0 | Team captaincy flag. |
| `set_piece_role` | `VARCHAR(64)` | FPL Set Piece Order | Penalties, free-kicks, corner duties | Special ball-striking responsibilities. |

---

### 2.4 `availability` (577 rows)
*Player fitness status, injury descriptions, and suspension tracking.*

> **Limitation (2026-10-06):** this table is a single snapshot of the current FPL status at fetch time. There is no injury or suspension history, so it cannot be used as a historical feature and the project must not claim injury-aware predictions.

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `player_id` | `VARCHAR(16)` | FPL API | Foreign key to `players.player_id` | Player ID. |
| `date` | `DATE` | Snapshot Date | Extraction date | Date of status assessment. |
| `status` | `VARCHAR(16)` | FPL Status Code | `"fit"`, `"injured"`, `"suspended"`, `"doubtful"` | Current availability category. |
| `injury_type` | `VARCHAR(128)` | FPL News Feed | Medical description | Nature of injury or recovery timeline. |
| `expected_return_date`| `DATE` | Medical Report | Return date if announced | Target return fixture date. |
| `days_absent` | `INT` | Medical Tracker | Days sidelined | Cumulative days unavailable. |
| `matches_missed`| `INT` | Fixture Tracker | Fixtures missed | Number of consecutive club fixtures missed. |
| `suspension_risk` | `BOOLEAN` | Disciplinary Tracker| 1 if on 4/9 yellow cards | Imminent suspension risk flag. |
| `source` | `VARCHAR(32)` | API Attribution | `"Official FPL API"` | Ingestion source. |

---

### 2.5 `odds` (1,900 rows)
*Closing betting odds and implied market probabilities used as benchmark baselines.*

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Canonical Format | Foreign key to `matches.match_id` | Match ID. |
| `bookmaker` | `VARCHAR(32)` | Football-Data | `"Bet365"` | Odds provider name. |
| `home_odds` | `FLOAT` | Football-Data | Decimal payout for Home Win (`B365H`) | Closing decimal odds for home win. |
| `draw_odds` | `FLOAT` | Football-Data | Decimal payout for Draw (`B365D`) | Closing decimal odds for draw. |
| `away_odds` | `FLOAT` | Football-Data | Decimal payout for Away Win (`B365A`) | Closing decimal odds for away win. |
| `over_2_5_odds` | `FLOAT` | Football-Data | Decimal payout for Total Goals > 2.5 | Decimal odds for over 2.5 goals. |
| `under_2_5_odds`| `FLOAT` | Football-Data | Decimal payout for Total Goals < 2.5 | Decimal odds for under 2.5 goals. |
| `implied_home_prob`| `FLOAT` | Normalized Inversion | `(1/home_odds) / (1/h + 1/d + 1/a)` | Overround-removed market probability of Home Win. |
| `implied_draw_prob`| `FLOAT` | Normalized Inversion | `(1/draw_odds) / (1/h + 1/d + 1/a)` | Overround-removed market probability of Draw. |
| `implied_away_prob`| `FLOAT` | Normalized Inversion | `(1/away_odds) / (1/h + 1/d + 1/a)` | Overround-removed market probability of Away Win. |

---

### 2.6 `lineups` (55,174 rows)
*Historical starting XI and substitute appearance configurations.*

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Understat Match Map| Foreign key to `matches.match_id` | Match ID. |
| `player_id` | `VARCHAR(16)` | Understat Player ID| Foreign key to `player_id` | Player ID. |
| `team_id` | `VARCHAR(3)` | Entity Resolver | Canonical 3-letter team ID | Team represented. |
| `is_starter` | `BOOLEAN` | Understat Position | 1 if named in starting XI, 0 if Sub | Starter status indicator. |
| `is_bench` | `BOOLEAN` | Understat Position | 1 if appeared as substitute | Substitute appearance indicator. |
| `formation_slot`| `VARCHAR(8)` | Understat Roster | `GK`, `DC`, `DR`, `DL`, `MC`, `FW`, etc. | Exact pitch tactical formation slot. |

---

### 2.7 `player_match_stats` (55,174 rows)
*Granular individual match performance logs across all 1,900 matches.*

| Column Name | Data Type | Data Source | Calculation / Derivation | Description & Domain Meaning |
|---|---|---|---|---|
| `player_match_id` | `VARCHAR(48)` | Canonical Key | `PM_{match_id}_{player_id}` | Primary Key for appearance log. |
| `match_id` | `VARCHAR(32)` | Understat Map | Foreign key to `matches.match_id` | Match ID. |
| `player_id` | `VARCHAR(16)` | Understat | Player ID (`UND_{id}`) | Player ID. |
| `team_id` | `VARCHAR(3)` | Entity Resolver | Player's club ID | Team ID. |
| `opponent_team_id`| `VARCHAR(3)`| Fixture Bridge | Opposing club ID | Opponent Team ID. |
| `home_or_away` | `VARCHAR(8)` | Match Event | `"home"` or `"away"` | Venue indicator. |
| `position` | `VARCHAR(8)` | Understat | 17 pitch slots or `"Sub"` | Tactical pitch slot. |
| `minutes_played` | `INT` | Match Clock | Total minutes on pitch (0–90+) | Minutes played. |
| `starts` | `BOOLEAN` | Lineup Sheet | 1 if started fixture | Starting appearance flag. |
| `goals` | `INT` | Match Log | Goals scored | Goals scored. |
| `assists` | `INT` | Match Log | Direct goal assists | Assists provided. |
| `xg` | `FLOAT` | Understat Model | Sum of individual shot xG values | Individual Expected Goals. |
| `xa` | `FLOAT` | Understat Model | Sum of shot assists xG | Individual Expected Assists. |
| `shots` | `INT` | Understat Log | Total shots taken | Shot volume. |
| `shots_on_target` | `INT` | Shot Model | Shots on target estimate (`shots * 0.4`) | Accurate shot volume. |
| `key_passes` | `INT` | Understat Log | Passes directly leading to a shot | Shot creation actions. |
| `yellow_cards` | `INT` | Disciplinary Log | Yellow cards received | Disciplinary cautions. |
| `red_cards` | `INT` | Disciplinary Log | Red cards received | Expulsions. |
| `performance_score`| `FLOAT` | Formula (PLAN.md §5)| Weighted composite score formula | Custom match fantasy/performance score. |

---

## 3. Target Label Tables

### 3.1 `match_labels` (1,900 rows)
*Ground-truth outcome targets for match-level machine learning models.*

| Column Name | Data Type | Calculation Formula | Description & Target Type |
|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Matches Table Key | Match ID. |
| `result_label` | `VARCHAR(1)` | `"H"` if $h > a$, `"D"` if $h = a$, `"A"` if $a > h$ | **Primary Multi-Class Target**: Home Win (43.21%), Draw (22.79%), Away Win (34.00%). |
| `goal_difference_label`| `INT` | `home_goals - away_goals` | **Primary Regression Target**: Goal margin (mean +0.209, std 1.951). |
| `total_goals_label`| `INT` | `home_goals + away_goals` | **Secondary Regression Target**: Total match goals (mean 2.916). |
| `over_2_5_label` | `BOOLEAN` | `total_goals > 2.5` | **Binary Target**: High-scoring match indicator (55.58% positive). |

---

### 3.2 `player_labels` (55,174 rows)
*Ground-truth outcome targets for player-level machine learning models.*

| Column Name | Data Type | Calculation Formula | Description & Target Type |
|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Understat Match Key | Match ID. |
| `player_id` | `VARCHAR(16)` | Understat Player Key | Player ID. |
| `plays_label` | `BOOLEAN` | `minutes_played > 0` | **Binary Target**: Whether player participated in the match. |
| `minutes_label` | `INT` | `minutes_played` | **Regression Target**: Exact minutes played on pitch (0 to 90+). |
| `performance_label`| `FLOAT` | `performance_score` | **Regression Target**: Custom player performance score (mean 2.23, max 22.9). |
| `goal_involvement_label`| `BOOLEAN`| `(goals + assists) > 0` | **Binary Target**: Scored or assisted in match (14.15% positive rate). |
| `high_performance_label`| `BOOLEAN`| `performance_score >= 5.0` | **Binary Target**: Elite match performance flag (11.86% positive rate). |

---

## 4. Feature Engineering Tables (`src/features/`)

### 4.1 `team_features` (3,800 rows: 2 rows per match for Home & Away)
*Pre-match rolling form, venue splits, rest days, and fixture congestion.*

| Column Name | Data Type | Calculation Method & Formula | Description & Football Interpretation |
|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Foreign Key | Match ID. |
| `team_id` | `VARCHAR(3)` | Foreign Key | Team ID. |
| `is_home` | `BOOLEAN` | 1 if home team, 0 if away | Venue context. |
| `points_last_5` | `FLOAT` | $\sum_{i=1}^k \text{pts}_i + (5 - k) \times 1.35$ | Rolling points earned over last 5 matches (Bayesian shrunk for $k < 5$). |
| `goals_scored_last_5`| `FLOAT`| $\sum_{i=1}^k \text{gf}_i + (5 - k) \times 1.45$ | Goals scored over last 5 matches. |
| `goals_conceded_last_5`| `FLOAT`| $\sum_{i=1}^k \text{ga}_i + (5 - k) \times 1.45$| Goals conceded over last 5 matches. |
| `goal_diff_last_5` | `FLOAT` | `goals_scored_last_5 - goals_conceded_last_5` | Goal difference form over last 5 matches. |
| `xg_for_last_5` | `FLOAT` | $\sum_{i=1}^k \text{xgf}_i + (5 - k) \times 1.40$ | Expected goals created over last 5 matches. |
| `xg_against_last_5`| `FLOAT`| $\sum_{i=1}^k \text{xga}_i + (5 - k) \times 1.40$ | Expected goals conceded over last 5 matches. |
| `xg_diff_last_5` | `FLOAT` | `xg_for_last_5 - xg_against_last_5` | Net expected goal differential form. |
| `shots_for_last_5` | `FLOAT` | $\sum_{i=1}^k \text{sf}_i + (5 - k) \times 12.5$ | Shot volume generated over last 5 matches. |
| `shots_against_last_5`| `FLOAT`| $\sum_{i=1}^k \text{sa}_i + (5 - k) \times 12.5$| Shot volume conceded over last 5 matches. |
| `clean_sheets_last_5`| `INT` | Count of clean sheets in last 5 matches | Defensive shutouts in last 5 fixtures. |
| `venue_points_last_5`| `FLOAT`| Rolling points earned in last 5 home/away matches | Venue-specific point form. |
| `venue_goal_diff_last_5`| `FLOAT`| Rolling goal diff in last 5 home/away matches | Venue-specific goal difference form. |
| `venue_xg_diff_last_5`| `FLOAT`| Rolling xG diff in last 5 home/away matches | Venue-specific net xG form. |
| `rest_days` | `INT` | `(match_date - prev_match_date).days` (cap 30) | Recovery days since previous competitive match. |
| `matches_last_7_days`| `INT` | Count of matches played in prior 7 days | Short-term fixture congestion / fatigue indicator. |
| `matches_last_14_days`| `INT`| Count of matches played in prior 14 days | Medium-term fixture workload indicator. |

---

### 4.2 `player_features` (55,174 rows)
*Context-aware, exposure-weighted, schedule-adjusted player pre-match features.*

| Column Name | Data Type | Calculation Formula | Description & Meaning |
|---|---|---|---|
| `player_match_id` | `VARCHAR(48)` | Primary Key | Appearance ID. |
| `match_id` | `VARCHAR(32)` | Canonical Match ID | Match ID. |
| `player_id` | `VARCHAR(16)` | Player ID | Player ID. |
| `team_id` | `VARCHAR(3)` | Team ID | Club ID. |
| `opponent_team_id`| `VARCHAR(3)`| Opponent Team ID | Opponent Club ID. |
| `date` | `DATE` | Match Kickoff Date | Match Date. |
| `season` | `VARCHAR(9)` | Season period | Season. |
| `matchweek` | `INT` | Matchweek number | Matchweek. |
| `is_home` | `BOOLEAN` | 1 if home, 0 if away | Home advantage context. |
| `position_group` | `VARCHAR(4)` | `GK`, `DEF`, `MID`, `FWD` | High-level position group. |
| `role_group` | `VARCHAR(8)` | 7-Role Taxonomy | Granular role (`GK`, `CB`, `FB_WB`, `DM`, `CM`, `AM_WING`, `ST_CF`). |
| `is_starter` | `BOOLEAN` | 1 if started | Starter status. |
| `minutes_last_1` | `INT` | Minutes in previous match | Immediate involvement indicator. |
| `minutes_last_3` | `INT` | Mean minutes over last 3 matches | Short-term role stability. |
| `minutes_last_5` | `INT` | Mean minutes over last 5 matches | Core squad involvement. |
| `starts_last_5` | `INT` | Starts in last 5 matches | Starting frequency. |
| `start_rate_last_5`| `FLOAT`| `starts_last_5 / 5.0` | Probability proxy for starting ($P(\text{start})$). |
| `avg_minutes_last_5`| `FLOAT`| `sum(minutes) / count` | Average minutes per appearance. |
| `goals_last_5` | `INT` | Sum of goals in last 5 games | Recent goal output. |
| `assists_last_5` | `INT` | Sum of assists in last 5 games | Recent assist output. |
| `goal_involvements_last_5`| `INT`| `goals + assists` | Recent direct offensive involvement. |
| `xg_last_5` | `FLOAT` | Sum of xG in last 5 games | Recent expected goal threat. |
| `xa_last_5` | `FLOAT` | Sum of xA in last 5 games | Recent expected assist creation. |
| `shots_last_5` | `INT` | Sum of shots in last 5 games | Recent shot volume. |
| `shots_on_target_last_5`| `INT`| Sum of shots on target in last 5 | Recent shot accuracy. |
| `key_passes_last_5`| `INT` | Sum of key passes in last 5 games | Recent chance creation actions. |
| `clean_sheets_last_5`| `INT`| Clean sheets with $\ge 60$ mins | Recent defensive stability. |
| `cards_last_5` | `INT` | Yellows + reds in last 5 games | Disciplinary risk factor. |
| `perf_score_last_1`| `FLOAT`| Performance score in previous match | Form recency indicator. |
| `perf_score_last_3`| `FLOAT`| Mean performance score over last 3 | Short-term form. |
| `perf_score_last_5`| `FLOAT`| Mean performance score over last 5 | Medium-term form baseline. |
| `xg_per_90_last_5` | `FLOAT` | $\frac{\sum w_i \cdot \text{xg}_i}{\sum w_i \cdot (\text{min}_i/90) + 0.05}$ | Exposure-weighted xG rate per 90 minutes. |
| `xa_per_90_last_5` | `FLOAT` | $\frac{\sum w_i \cdot \text{xa}_i}{\sum w_i \cdot (\text{min}_i/90) + 0.05}$ | Exposure-weighted xA rate per 90 minutes. |
| `shots_per_90_last_5`| `FLOAT`| $\frac{\sum w_i \cdot \text{shots}_i}{\sum w_i \cdot (\text{min}_i/90) + 0.05}$| Exposure-weighted shot rate per 90 minutes. |
| `key_passes_per_90_last_5`| `FLOAT`| $\frac{\sum w_i \cdot \text{kp}_i}{\sum w_i \cdot (\text{min}_i/90) + 0.05}$| Exposure-weighted key pass rate per 90 minutes. |
| `perf_per_90_last_5`| `FLOAT`| $\frac{\sum w_i \cdot \text{perf}_i}{\sum w_i \cdot (\text{min}_i/90) + 0.05}$| Exposure-weighted fantasy/perf score rate per 90. |
| `schedule_adjusted_xg_last_5`| `FLOAT`| `xg_per_90 * (opp_xga / 1.40)` | xG rate adjusted for opponent defensive weakness. |
| `schedule_adjusted_perf_last_5`| `FLOAT`| Attacker: `perf * (opp_xga/1.40)`<br>Defender: `perf * (1.40/opp_xgf)` | Performance form adjusted for opponent unit quality. |
| `opp_team_elo` | `FLOAT` | Opponent pre-match Elo rating | Overall quality of upcoming opponent. |
| `opp_defense_xga_last_5`| `FLOAT`| Opponent recent xGA per match | Opponent defensive vulnerability. |
| `opp_attack_xg_last_5`| `FLOAT`| Opponent recent xG per match | Opponent attacking firepower. |
| `days_since_last_match`| `INT` | Days since player's previous match | Rest and freshness indicator. |
| `minutes_last_7_days`| `INT` | Cumulative minutes in last 7 days | Short-term physical load. |
| `minutes_last_14_days`| `INT`| Cumulative minutes in last 14 days | Cumulative physical workload. |
| `role_adjusted_perf_last_5`| `FLOAT`| $\frac{\text{perf\_5} - \mu_{\text{role}, <T}}{\sigma_{\text{role}, <T} + \epsilon}$ | **Leak-free expanding role z-score** of performance. |
| `role_adjusted_xg_last_5`| `FLOAT`| $\frac{\text{xg\_5} - \mu_{xg, <T}}{\sigma_{xg, <T} + \epsilon}$ | **Leak-free expanding role z-score** of xG. |
| `height_cm` | `FLOAT` | Wikipedia scraping | Player physical height. |
| `preferred_foot` | `VARCHAR(8)`| Wikipedia scraping | Dominant foot. |
| `age` | `FLOAT` | Derived from DOB | Age at fixture. |
| `is_penalty_taker` | `BOOLEAN` | 1 if primary penalty taker | Penalty taking duty flag. |
| `is_freekick_taker`| `BOOLEAN` | 1 if direct free-kick taker | Free-kick duty flag. |
| `is_corner_taker` | `BOOLEAN` | 1 if primary corner taker | Corner cross delivery duty flag. |
| `plays_label` ... `high_performance_label` | Targets | Joined from `player_labels` | Ground-truth player targets for model training. |

---

### 4.3 `match_features` (1,900 rows)
*Master match-level feature matrix for match outcome classification and scoreline regression.*

| Column Name | Data Type | Calculation Formula | Description & Meaning |
|---|---|---|---|
| `match_id` | `VARCHAR(32)` | Primary Key | Match ID. |
| `season`, `matchweek`, `date` | Identifiers | Match Context | Fixture timing context. |
| `home_team_id`, `away_team_id`| Identifiers | Team IDs | Competing clubs. |
| `venue` | `VARCHAR(64)` | Stadium Name | Stadium location. |
| `weather_temp_c`, `weather_rain`, `weather_wind_kmh` | Environment | Open-Meteo Weather | Kickoff ambient weather conditions. |
| `home_team_elo`, `away_team_elo` | `FLOAT` | Dynamic Elo Algorithm | Pre-match Elo ratings (1200–2000 range). |
| `elo_diff` | `FLOAT` | `home_team_elo - away_team_elo` | **Core Strength Differential**: Positive = Home edge. |
| `home/away_points_last_5` | `FLOAT` | Team Form Module | Rolling 5-game point totals. |
| `points_diff_last_5` | `FLOAT` | `home_pts_5 - away_pts_5` | Form momentum gap. |
| `home/away_xg_for_last_5`, `home/away_xg_against_last_5` | `FLOAT` | Team Form Module | Rolling 5-game expected goal attack and defense. |
| `xg_diff_form_last_5` | `FLOAT` | `(home_xg_diff) - (away_xg_diff)` | **Pre-Match xG Differential**: Correlates $r=0.686$ with goal margin. |
| `home/away_shots_for_last_5` | `FLOAT` | Team Form Module | Shot volume momentum. |
| `home/away_clean_sheets_last_5`| `INT` | Team Form Module | Recent defensive stability. |
| `home/away_venue_points_last_5`| `FLOAT` | Venue Form Module | Home-only vs Away-only form. |
| `home/away_venue_xg_diff_last_5`| `FLOAT`| Venue Form Module | Venue-specific net xG quality. |
| `home/away_rest_days`, `rest_days_diff` | `INT` | Match Schedule | Rest disparity between clubs. |
| `home/away_matches_last_7/14_days` | `INT` | Fixture Congestion | Fatigue and squad rotation pressure. |
| `home_attack_score`, `away_attack_score` | `FLOAT` | $\sum_{\text{FWD/AM}} (2 \cdot \text{adj\_xg} + 0.5 \cdot \text{perf})$ | **Position-Weighted Starting XI Attacking Firepower**. |
| `home_defense_score`, `away_defense_score`| `FLOAT` | $\sum_{\text{DEF/GK}} (0.4 \cdot \text{cs} + 0.5 \cdot \text{perf})$ | **Position-Weighted Starting XI Defensive Wall**. |
| `home_creativity_score`, `away_creativity_score`| `FLOAT` | $\sum_{\text{MID}} (\text{kp} + 2 \cdot \text{xa})$ | Midfield ball progression and creation threat. |
| `home_set_piece_score`, `away_set_piece_score` | `FLOAT` | $(3 \cdot \text{pen} + 2 \cdot \text{fk} + 1.5 \cdot \text{cor}) \cdot \frac{\text{height}}{180}$ | Dead-ball and aerial delivery threat. |
| `attack_vs_defense_home_edge` | `FLOAT` | `home_attack_score - away_defense_score` | Direct clash margin: Home Attack vs Away Defense. |
| `attack_vs_defense_away_edge` | `FLOAT` | `away_attack_score - home_defense_score` | Direct clash margin: Away Attack vs Home Defense. |
| `attack_vs_defense_ratio_home`| `FLOAT` | `home_attack_score / away_defense_score` | Non-linear clash ratio. |
| `attack_vs_defense_ratio_away`| `FLOAT` | `away_attack_score / home_defense_score` | Non-linear clash ratio. |
| `creativity_clash_diff` | `FLOAT` | `home_creativity - away_creativity` | Battle for midfield control. |
| `home_odds`, `draw_odds`, `away_odds` | `FLOAT` | Bet365 Closing Odds | Decimal market odds benchmark. |
| `implied_home/draw/away_prob` | `FLOAT` | Overround-Free Implied Probability | Bookmaker probability baseline for log loss benchmarks. |
| `result_label` (H/D/A), `goal_difference_label`, `total_goals_label`, `over_2_5_label` | Targets | Joined from `match_labels` | Ground-truth match targets. |

## Other sources outside `data/processed/`

- FotMob tables (`data/raw/fotmob/fotmob_*.csv`): columns are listed in the docstring of
  `src/data_collection/fotmob_tables.py`; coverage and checks in `docs/fotmob_source_assessment.md`.
- Transfermarkt tables (`data/raw/transfermarkt/tm_*.csv`): see `src/data_collection/transfermarkt_fetcher.py`.
- Phase B history and B2 frozen inputs (`data/phase_b/`): see `src/data_collection/historical_backfill.py`
  and `experiments/b2_*.py`.
