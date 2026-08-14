# Project Document: Combined Football Match Outcome and Player Performance Prediction

## 1. What We Are Building

A football prediction system that combines **team-level match outcome prediction** with **player-level performance prediction**.

Given an upcoming fixture, the system will predict:

### Match-level outputs

- Home win probability
- Draw probability
- Away win probability
- Expected goal difference
- Optional: total goals / over-under probability

### Player-level outputs

- Probability player plays
- Expected minutes
- Expected performance score or fantasy points
- Optional: goal involvement probability

The system can be built in two ways:

1. **Pipeline approach**
   - Predict player availability/performance.
   - Aggregate player predictions into team strength features.
   - Predict match outcome.

2. **Multi-task deep learning approach**
   - One shared model learns player and team representations.
   - Separate output heads predict match result and player performance.

For a strong project, use the **pipeline first**, then upgrade to a **multi-task DL model**.

---

## 2. What Problem It Solves

Traditional match prediction models often use only team-level data:

- League position
- Recent form
- Goals scored/conceded
- Home/away record

But real match outcomes depend heavily on player-level context:

- Injuries
- Suspensions
- Rotation risk
- Player form
- Fatigue
- Positional matchups
- Set-piece takers
- Squad depth

This project solves:

> How can we predict football match outcomes more realistically by combining team context with player availability, form, fatigue, and matchup features?

It also solves a secondary problem:

> Which players are likely to perform well in an upcoming match?

This is useful for:

- Football analytics
- Fantasy football
- Scouting
- Betting analytics, if used responsibly
- Match preview generation
- Team strategy analysis

---

## 3. Project Scope

### Recommended MVP scope

- One league only
- 3 to 5 seasons
- Pre-match prediction only
- Outfield players and goalkeepers included
- Player target: custom performance score or fantasy-like score
- Match target: home/draw/away probabilities and goal difference

### Suggested leagues

Choose one:

- English Premier League
- La Liga
- Bundesliga
- Serie A
- Ligue 1

For easiest data availability:

> Premier League or top 5 European leagues.

---

## 4. Target Variables

### Match targets

| Target | Type | Description |
|---|---|---|
| `result_label` | Multi-class | H = Home win, D = Draw, A = Away win |
| `goal_difference_label` | Regression | Home goals minus away goals |
| `total_goals_label` | Regression | Home goals plus away goals |
| `over_2_5_label` | Binary | Optional: total goals > 2.5 |

### Player targets

| Target | Type | Description |
|---|---|---|
| `plays_label` | Binary | 1 if player plays at least 1 minute |
| `minutes_label` | Regression | Expected minutes played |
| `performance_label` | Regression | Expected fantasy/performance score |
| `goal_involvement_label` | Binary | Goal or assist |
| `high_performance_label` | Binary | Performance score above threshold |

---

## 5. Player Performance Score Definition

If official fantasy points are hard to collect, create a consistent custom score.

Example:

```text
performance_score =
    2 * (minutes / 90)
  + 4 * goals
  + 3 * assists
  + 0.5 * shots_on_target
  + 0.3 * key_passes
  + 0.2 * successful_dribbles
  + 0.1 * progressive_passes
  + 0.1 * progressive_carries
  + 0.2 * tackles
  + 0.2 * interceptions
  + 0.1 * clearances
  + 0.1 * aerials_won
  - 1 * yellow_cards
  - 3 * red_cards
  + 2 * clean_sheet_bonus_for_defender_or_gk
```

You can simplify or replace this with official fantasy points if available.

---

# 6. Final Data Schema

Below is the recommended schema.

---

## 6.1 `teams`

Stores team master data.

| Column | Type | Description |
|---|---|---|
| `team_id` | string | Primary key |
| `team_name` | string | Team name |
| `league` | string | League name |
| `country` | string | Country |
| `stadium` | string | Home stadium |
| `squad_market_value` | float | Total squad value |
| `squad_depth_score` | float | Optional squad depth estimate |

---

## 6.2 `players`

Stores player master data.

| Column | Type | Description |
|---|---|---|
| `player_id` | string | Primary key |
| `player_name` | string | Player name |
| `date_of_birth` | date | Birth date |
| `age` | int | Age |
| `height_cm` | float | Height |
| `primary_position` | string | GK, DEF, MID, FWD |
| `detailed_position` | string | CB, LB, RW, ST, etc. |
| `preferred_foot` | string | Left/right/both |
| `current_team_id` | string | Foreign key to teams |
| `market_value` | float | Player market value |
| `is_captain` | bool | Optional |
| `set_piece_role` | string | Penalty/corner/free-kick taker |

---

## 6.3 `matches`

Stores match-level information.

| Column | Type | Description |
|---|---|---|
| `match_id` | string | Primary key |
| `season` | string | Example: 2023/24 |
| `competition` | string | League name |
| `matchweek` | int | Matchweek number |
| `date` | date | Match date |
| `kickoff_time` | time | Kickoff time |
| `home_team_id` | string | Foreign key |
| `away_team_id` | string | Foreign key |
| `venue` | string | Stadium |
| `home_goals` | int | Final home goals |
| `away_goals` | int | Final away goals |
| `home_xg` | float | Home expected goals |
| `away_xg` | float | Away expected goals |
| `referee` | string | Optional |
| `attendance` | int | Optional |
| `weather_temp_c` | float | Optional |
| `weather_rain` | float | Optional rain probability |
| `weather_wind_kmh` | float | Optional |
| `status` | string | Finished/scheduled |

---

## 6.4 `team_match_stats`

Stores team stats for each match.

| Column | Type | Description |
|---|---|---|
| `match_id` | string | Foreign key |
| `team_id` | string | Team |
| `opponent_team_id` | string | Opponent |
| `home_or_away` | string | Home/away |
| `formation` | string | Example: 4-3-3 |
| `goals` | int | Goals scored |
| `xg` | float | Expected goals |
| `xg_against` | float | Expected goals conceded |
| `possession_pct` | float | Possession |
| `shots` | int | Total shots |
| `shots_on_target` | int | Shots on target |
| `passes_attempted` | int | Passes attempted |
| `passes_completed` | int | Passes completed |
| `pass_completion_pct` | float | Pass accuracy |
| `progressive_passes` | int | Progressive passes |
| `progressive_carries` | int | Progressive carries |
| `tackles` | int | Tackles |
| `interceptions` | int | Interceptions |
| `clearances` | int | Clearances |
| `corners` | int | Corners |
| `fouls` | int | Fouls committed |
| `yellow_cards` | int | Yellow cards |
| `red_cards` | int | Red cards |
| `ppda` | float | Pressing intensity |
| `set_piece_goals` | int | Optional |

---

## 6.5 `player_match_stats`

Core table for player performance.

| Column | Type | Description |
|---|---|---|
| `player_match_id` | string | Primary key |
| `match_id` | string | Foreign key |
| `player_id` | string | Foreign key |
| `team_id` | string | Player team |
| `opponent_team_id` | string | Opponent |
| `home_or_away` | string | Home/away |
| `position` | string | Player position in match |
| `minutes_played` | int | Minutes played |
| `starts` | bool | Started match |
| `goals` | int | Goals |
| `assists` | int | Assists |
| `xg` | float | Expected goals |
| `xa` | float | Expected assists |
| `shots` | int | Total shots |
| `shots_on_target` | int | Shots on target |
| `key_passes` | int | Chance-creating passes |
| `passes_attempted` | int | Passes attempted |
| `passes_completed` | int | Passes completed |
| `progressive_passes` | int | Progressive passes |
| `progressive_carries` | int | Progressive carries |
| `successful_dribbles` | int | Successful dribbles |
| `touches` | int | Total touches |
| `touches_in_attacking_box` | int | Attacking box touches |
| `tackles` | int | Tackles |
| `interceptions` | int | Interceptions |
| `clearances` | int | Clearances |
| `duels_won` | int | Duels won |
| `aerials_won` | int | Aerial duels won |
| `fouls_committed` | int | Fouls committed |
| `fouls_drawn` | int | Fouls suffered |
| `yellow_cards` | int | Yellow cards |
| `red_cards` | int | Red cards |
| `penalties_won` | int | Penalties won |
| `penalties_conceded` | int | Penalties conceded |
| `penalties_scored` | int | Penalties scored |
| `penalties_missed` | int | Penalties missed |
| `rating` | float | Optional media rating |
| `performance_score` | float | Target score |

---

## 6.6 `lineups`

Stores expected or confirmed lineups.

| Column | Type | Description |
|---|---|---|
| `match_id` | string | Foreign key |
| `player_id` | string | Foreign key |
| `team_id` | string | Team |
| `is_starter` | bool | Started match |
| `is_bench` | bool | Bench |
| `formation_slot` | string | Example: RW, LB |
| `subbed_in_minute` | int | Minute substituted in |
| `subbed_out_minute` | int | Minute substituted out |

For prediction, distinguish:

- Historical lineup data
- Pre-match predicted lineup
- Confirmed lineup, if available close to kickoff

---

## 6.7 `availability`

Stores injuries, suspensions, and availability risk.

| Column | Type | Description |
|---|---|---|
| `player_id` | string | Foreign key |
| `date` | date | Record date |
| `status` | string | Fit/doubtful/injured/suspended |
| `injury_type` | string | Optional |
| `expected_return_date` | date | Optional |
| `days_absent` | int | Optional |
| `matches_missed` | int | Optional |
| `suspension_risk` | bool | Near suspension |
| `source` | string | Data source |

---

## 6.8 `odds`

Stores betting odds. Used mainly as benchmark.

| Column | Type | Description |
|---|---|---|
| `match_id` | string | Foreign key |
| `bookmaker` | string | Bookmaker name |
| `home_odds` | float | Home win odds |
| `draw_odds` | float | Draw odds |
| `away_odds` | float | Away win odds |
| `over_2_5_odds` | float | Optional |
| `under_2_5_odds` | float | Optional |
| `asian_handicap_line` | float | Optional |
| `asian_handicap_home_odds` | float | Optional |
| `asian_handicap_away_odds` | float | Optional |
| `implied_home_prob` | float | Normalized probability |
| `implied_draw_prob` | float | Normalized probability |
| `implied_away_prob` | float | Normalized probability |

---

## 6.9 `labels`

Stores prediction targets.

### Match labels

| Column | Type | Description |
|---|---|---|
| `match_id` | string | Primary key |
| `result_label` | string | H/D/A |
| `goal_difference_label` | int | Home goals - away goals |
| `total_goals_label` | int | Home goals + away goals |
| `over_2_5_label` | bool | Optional |

### Player labels

| Column | Type | Description |
|---|---|---|
| `match_id` | string | Foreign key |
| `player_id` | string | Foreign key |
| `plays_label` | bool | Played or not |
| `minutes_label` | int | Minutes played |
| `performance_label` | float | Fantasy/performance score |
| `goal_involvement_label` | bool | Goal or assist |
| `high_performance_label` | bool | Score above threshold |

---

# 7. Required Features

These are not raw tables but generated model inputs.

---

## 7.1 Team Features

Generated for each team before kickoff.

| Feature | Description |
|---|---|
| `elo_rating` | Team strength rating |
| `league_position` | Current league position |
| `points_last_5` | Points from last 5 matches |
| `goals_scored_last_5` | Goals scored |
| `goals_conceded_last_5` | Goals conceded |
| `xg_for_last_5` | Expected goals for |
| `xg_against_last_5` | Expected goals against |
| `shots_for_last_5` | Shots created |
| `shots_against_last_5` | Shots allowed |
| `possession_avg_last_5` | Possession average |
| `clean_sheets_last_5` | Defensive form |
| `home_form_last_5` | Home-only form |
| `away_form_last_5` | Away-only form |
| `rest_days` | Days since previous match |
| `matches_last_7_days` | Fixture congestion |
| `matches_last_14_days` | Fixture congestion |
| `travel_distance_km` | Away travel estimate |
| `injured_players_count` | Squad availability |
| `suspended_players_count` | Squad availability |
| `expected_xi_strength` | Aggregated player strength |
| `squad_market_value` | Squad quality proxy |
| `head_to_head_last_5` | Optional historical matchup |
| `match_importance` | Title race, relegation, mid-table |

---

## 7.2 Player Features

Generated for each player before kickoff.

| Feature | Description |
|---|---|
| `age` | Player age |
| `primary_position` | Position group |
| `detailed_position` | Specific role |
| `minutes_last_1` | Recent involvement |
| `minutes_last_3` | Recent involvement |
| `minutes_last_5` | Recent involvement |
| `goals_last_5` | Recent goals |
| `assists_last_5` | Recent assists |
| `goal_involvements_last_5` | Goals + assists |
| `xg_last_5` | Expected goals |
| `xa_last_5` | Expected assists |
| `shots_last_5` | Shot volume |
| `shots_on_target_last_5` | Shot quality |
| `key_passes_last_5` | Creativity |
| `progressive_actions_last_5` | Ball progression |
| `successful_dribbles_last_5` | 1v1 ability |
| `touches_in_box_last_5` | Attacking involvement |
| `tackles_last_5` | Defensive actions |
| `interceptions_last_5` | Defensive positioning |
| `duels_won_last_5` | Physical output |
| `aerials_won_last_5` | Aerial threat |
| `cards_last_5` | Discipline risk |
| `rating_last_5` | Optional form proxy |
| `performance_score_last_5` | Target history |
| `per_90_stats_last_5` | Minute-normalized form |
| `days_since_last_match` | Fatigue/rest |
| `minutes_last_7_days` | Load |
| `minutes_last_14_days` | Load |
| `injury_flag` | Availability |
| `suspension_flag` | Availability |
| `rotation_risk` | Bench likelihood |
| `set_piece_role` | Set-piece value |
| `penalty_taker_flag` | Penalty upside |
| `opponent_position_weakness` | Matchup feature |
| `home_away_split_form` | Venue-based form |
| `history_vs_opponent` | Optional matchup history |

---

## 7.3 Match Features

Generated for each fixture.

| Feature | Description |
|---|---|
| `home_team_elo` | Home strength |
| `away_team_elo` | Away strength |
| `elo_diff` | Strength gap |
| `home_team_form` | Recent form |
| `away_team_form` | Recent form |
| `home_team_xg_form` | Attack quality |
| `away_team_xg_form` | Attack quality |
| `home_team_xga_form` | Defensive vulnerability |
| `away_team_xga_form` | Defensive vulnerability |
| `home_rest_days` | Fatigue |
| `away_rest_days` | Fatigue |
| `home_injury_count` | Availability |
| `away_injury_count` | Availability |
| `home_expected_xi_score` | Predicted lineup strength |
| `away_expected_xi_score` | Predicted lineup strength |
| `home_attack_score` | Aggregated attacking threat |
| `away_attack_score` | Aggregated attacking threat |
| `home_defense_score` | Aggregated defensive strength |
| `away_defense_score` | Aggregated defensive strength |
| `midfield_control_score` | Midfield strength |
| `set_piece_score` | Set-piece threat |
| `weather_rain` | Match conditions |
| `weather_wind` | Match conditions |
| `match_importance` | Motivation/context |
| `bookmaker_implied_probs` | Benchmark only |

---

# 8. Data Sources

## Recommended MVP sources

| Data needed | Source | Notes |
|---|---|---|
| Fixtures, results, odds | Football-Data.co.uk | Free CSV, good for results and odds |
| Player match stats | FBref | Detailed stats; check scraping policy |
| xG/xA data | Understat / FBref | Available for major leagues |
| Lineups, injuries, market values | Transfermarkt | Rich data; scraping may be restricted |
| Team/player metadata | FBref / Transfermarkt | Useful for IDs and positions |
| Weather | Open-Meteo / OpenWeather | Use venue + date |
| Elo ratings | Club Elo / compute yourself | Optional |
| Event-level data | StatsBomb Open Data | High quality but limited competitions |
| Live fixtures/injuries/lineups | API-Football / Sportmonks | Paid/free tiers, easier structured access |
| Fantasy points | Official fantasy API if available | Example: FPL for Premier League |

---

## Recommended source combination

### Easiest MVP

Use:

1. **Football-Data.co.uk**
   - Match results
   - Fixtures
   - Odds

2. **FBref**
   - Player match logs
   - Team match logs
   - Some advanced stats

3. **Understat**
   - xG and xA, if league supported

4. **Transfermarkt**
   - Injuries
   - Suspensions
   - Market values
   - Lineups, if needed

5. **Open-Meteo**
   - Historical weather

This gives a strong structured project without needing expensive APIs.

---

## Advanced source combination

Use:

1. **StatsBomb Open Data**
   - Event-level passes, shots, carries, pressures

2. **FBref**
   - Season-level and match-level player stats

3. **API-Football or Sportmonks**
   - Fixtures, lineups, injuries, odds

4. **Official fantasy API**
   - Real fantasy scoring and ownership, if available

This version is stronger but harder.

---

# 9. Model Design

## 9.1 Baseline Models

Always build baselines first.

### Match baselines

| Baseline | Description |
|---|---|
| Home-win majority baseline | Predict most common outcome |
| Form baseline | Use last 5 match points |
| Elo baseline | Use Elo rating difference |
| Bookmaker baseline | Use normalized odds probabilities |

### Player baselines

| Baseline | Description |
|---|---|
| Position average | Average score by position |
| Last match baseline | Use previous match score |
| Rolling average | Average last 3/5 matches |
| Minutes-adjusted average | Per-90 rolling average |

---

## 9.2 Machine Learning Pipeline

### Step 1: Predict player availability

Target:

```text
P(player plays)
```

Model:

- Logistic Regression
- XGBoost
- LightGBM
- Neural network

Features:

- Injury status
- Suspension status
- Recent minutes
- Fixture congestion
- Squad depth
- Rotation risk
- Match importance

---

### Step 2: Predict expected minutes

Target:

```text
expected_minutes | player plays
```

Model:

- Regression model
- XGBoost/LightGBM
- Sequence model, optional

---

### Step 3: Predict player performance

Target:

```text
expected_performance_score | player plays
```

Final player prediction:

```text
final_expected_score =
    P(plays)
  * expected_minutes_factor
  * expected_score_if_plays
```

---

### Step 4: Aggregate player predictions into team features

For each team:

```text
team_attack_score =
    sum(expected_score for attacking players)

team_defense_score =
    sum(expected_score for defenders/GK)

team_creativity_score =
    sum(expected_xa + key_passes)

team_set_piece_score =
    set-piece takers + aerial threat

team_expected_xi_score =
    weighted sum of likely starters
```

Use position-specific weights.

---

### Step 5: Predict match outcome

Target:

```text
Home / Draw / Away
```

Features:

- Team form
- Elo
- xG form
- Injuries
- Fatigue
- Home/away
- Weather
- Aggregated player scores
- Bookmaker odds, only as benchmark if allowed

Models:

- Logistic Regression
- XGBoost/LightGBM
- Neural network
- Sequence model
- Multi-task DL model

---

## 9.3 Deep Learning Architecture

Recommended DL approach:

### Input blocks

1. Player sequence features
2. Team sequence features
3. Opponent features
4. Fatigue/injury features
5. Match context features
6. Categorical embeddings

### Player sequence

For each player, use last N matches:

```text
[player_match_1, player_match_2, ..., player_match_N]
```

Each step includes:

- Minutes
- Goals
- Assists
- xG
- xA
- Shots
- Defensive actions
- Opponent strength
- Home/away
- Fatigue

### Architecture

```text
Player history sequence
        ↓
Embedding + normalization
        ↓
LSTM / GRU / Transformer Encoder
        ↓
Player representation
        ↓
Position-aware attention pooling
        ↓
Team representation
        ↓
Concatenate team/context features
        ↓
Shared dense layers
        ↓
Multiple output heads
```

### Output heads

| Head | Output |
|---|---|
| Match head | Home/draw/away probabilities |
| Goal difference head | Expected goal difference |
| Player minutes head | Expected minutes |
| Player performance head | Expected performance score |
| Goal involvement head | Goal/assist probability |

---

## 9.4 Suggested Model Stack

### MVP

- Data cleaning: Python, Pandas
- Storage: CSV/SQLite
- Baselines: Pandas
- ML: LightGBM or XGBoost
- Evaluation: Scikit-learn

### Advanced

- Sequence DL: PyTorch or TensorFlow
- Entity embeddings for players/teams
- Transformer/LSTM encoder
- Multi-task loss

---

# 10. Training and Testing Strategy

## 10.1 Data Split

Use time-based splitting only.

Do not randomly shuffle matches.

Example:

```text
Train: Seasons 1 to 3
Validation: Season 4
Test: Season 5
```

Or walk-forward:

```text
Train Season 1 → Test Season 2
Train Seasons 1-2 → Test Season 3
Train Seasons 1-3 → Test Season 4
```

---

## 10.2 Avoid Data Leakage

Only use information available before kickoff.

Do not use:

- Final match stats
- Final league position
- Player’s future injury record
- End-of-season ratings
- Player’s actual minutes in the match being predicted
- Post-match news

If using confirmed lineups, clearly label the model as:

```text
late prediction model
```

If predicting days before the match, use:

```text
predicted lineup / availability model
```

---

## 10.3 Validation Approach

Use:

- Season-wise validation
- Walk-forward backtesting
- Position-wise validation
- Home/away validation
- Top players vs bench players validation

---

# 11. Metrics and Benchmarking

## 11.1 Match Outcome Metrics

| Metric | Use |
|---|---|
| Log loss | Probability quality |
| Brier score | Calibration and accuracy |
| Accuracy | Simple but incomplete |
| Macro F1 | Balanced multi-class performance |
| ROC-AUC one-vs-rest | Separation ability |
| Calibration error | Confidence reliability |
| Goal difference MAE | Scoreline regression quality |
| Total goals MAE | Optional goal volume quality |

### Match benchmarks

Compare against:

1. Majority class baseline
2. Home win baseline
3. Team form baseline
4. Elo baseline
5. Bookmaker implied probabilities

Important:

> Bookmaker closing probabilities are a very strong benchmark. If your model is close to them, it is doing well.

---

## 11.2 Player Availability Metrics

| Metric | Use |
|---|---|
| ROC-AUC | Overall separation |
| PR-AUC | Useful if many players do not play |
| Precision | Quality of predicted starters |
| Recall | Coverage of actual players |
| F1 score | Balance |
| Confusion matrix | Error analysis |

---

## 11.3 Player Minutes Metrics

| Metric | Use |
|---|---|
| MAE | Average minute error |
| RMSE | Penalizes large errors |
| Exact minute bucket accuracy | Example: 0, 1-30, 31-60, 61-90 |

---

## 11.4 Player Performance Metrics

| Metric | Use |
|---|---|
| MAE | Absolute score error |
| RMSE | Large error penalty |
| Spearman correlation | Ranking quality |
| Top-K precision | Ability to select best players |
| Top-K recall | Coverage of best players |
| NDCG@K | Ranked list quality |
| Fantasy simulation score | Practical usefulness |

### Player benchmarks

Compare against:

1. Position average
2. Last match score
3. Last 3 match average
4. Last 5 match average
5. Per-90 rolling average
6. XGBoost baseline

---

## 11.5 Combined Model Metrics

To evaluate whether player features improve match prediction:

### Ablation tests

| Model | Features |
|---|---|
| Team-only model | Team form, Elo, xG |
| Team + player aggregate model | Adds player availability/form |
| Team + player DL model | Uses player sequence embeddings |
| Full model | All features |

Check whether adding player features improves:

- Log loss
- Brier score
- Goal difference MAE
- Calibration

---

# 12. Benchmark Targets

Use realistic targets.

## Match prediction

A good MVP target:

```text
Beat majority-class baseline.
Beat simple form baseline.
Approach or beat Elo baseline.
Stay within reasonable distance of bookmaker log loss.
```

Do not expect to consistently beat bookmaker closing odds easily.

## Player prediction

A good MVP target:

```text
Reduce MAE by at least 5-10% compared to rolling average.
Improve Spearman correlation over last-5 average.
Improve Top-K precision over position average.
```

---

# 13. MVP Development Plan

## Phase 1: Data Collection

Tasks:

1. Choose league and seasons.
2. Download match results and odds.
3. Collect team match stats.
4. Collect player match stats.
5. Collect injuries/suspensions/market values.
6. Store everything in structured tables.

Output:

```text
matches.csv
teams.csv
players.csv
team_match_stats.csv
player_match_stats.csv
availability.csv
odds.csv
```

---

## Phase 2: Label Creation

Tasks:

1. Create match labels.
2. Create player performance score.
3. Create plays/minutes labels.
4. Create high-performance labels.

Output:

```text
match_labels.csv
player_labels.csv
```

---

## Phase 3: Feature Engineering

Tasks:

1. Create rolling player features.
2. Create per-90 features.
3. Create team form features.
4. Create opponent weakness features.
5. Create fatigue features.
6. Create injury/suspension features.
7. Create aggregated expected XI features.

Output:

```text
team_features.csv
player_features.csv
match_features.csv
```

---

## Phase 4: Baseline Models

Tasks:

1. Match baseline: home win rate.
2. Match baseline: form/Elo.
3. Player baseline: rolling average.
4. Train XGBoost/LightGBM models.

Output:

```text
Baseline metrics
```

---

## Phase 5: Advanced Model

Tasks:

1. Train sequence model for player history.
2. Aggregate player embeddings by team.
3. Train match outcome head.
4. Train player performance head.
5. Compare with baselines.

Output:

```text
DL model metrics
Ablation report
```

---

# 14. Recommended Final Build

## Project title

> Combined Football Match Outcome and Player Performance Prediction Using Player Form, Availability, and Team Context

## Core objective

> Predict match result probabilities and individual player performance for upcoming football fixtures using historical player, team, opponent, injury, fatigue, and match-context data.

## Primary targets

Match:

```text
result_label = Home / Draw / Away
goal_difference_label = home_goals - away_goals
```

Player:

```text
plays_label = whether player appears
minutes_label = expected minutes
performance_label = expected fantasy/performance score
```

## Primary data sources

```text
Football-Data.co.uk
FBref
Understat
Transfermarkt
Open-Meteo
Optional: StatsBomb Open Data / API-Football
```

## Primary models

MVP:

```text
LightGBM/XGBoost pipeline
```

Advanced:

```text
Transformer/LSTM multi-task model
```

## Primary evaluation

Match:

```text
Log loss, Brier score, calibration, accuracy, goal difference MAE
```

Player:

```text
MAE, Spearman correlation, Top-K precision, NDCG@K
```

Benchmarks:

```text
Majority baseline
Form baseline
Elo baseline
Rolling average baseline
Bookmaker odds baseline
```

---

# 15. Final Recommendation

Build this version first:

## MVP

> Use historical match and player data to predict player availability/performance, aggregate those predictions into team strength features, and predict match outcome.

## Why this is the best version

- Easier to debug than a full end-to-end DL model
- Player and match predictions remain interpretable
- Strong feature engineering opportunities
- Can later be upgraded to deep learning
- Works even without event-level tracking data
- Useful for analytics, fantasy, and match previews

## Best upgrade path

After MVP:

1. Add player sequence Transformer.
2. Add multi-task prediction.
3. Add event-level data if available.
4. Add lineup prediction model.
5. Add live/in-play prediction if desired.