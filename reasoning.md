
> **Superseded (audit 2026-10-11).** Numbers in this report were produced before the Phase A fixes and are not
> current: the Expected XI used a post-hoc squad pool (same-match leakage), 2025/26 player data was missing (21
> constant features), the temperature scaler saw holdout labels, the Bet365 benchmark was B365H/D/A *pre-closing*
> odds labelled as closing, and the Phase 6 'SoccerNet/SkillCorner/StatsBomb' features were hand-entered priors or
> renamed proxies of goals/shots/rest days, not data from those sources. Current numbers:
> `docs/benchmark_2025_2026.md` (2025/26 holdout: ensemble 1.0413 log loss vs Bet365 pre-closing 1.0185).

Your system is already well-structured, and the benchmarking is honest. The main conclusion from your results is:

> **You are close to the public-information ceiling, and the biggest remaining gains are probably not from “a deeper MLP”, but from better draw modelling, decision-threshold optimisation, ensembling, stricter leakage control, and stronger temporal/lineup features.**

Below is a full reasoning-based diagnosis and a prioritised improvement plan.

---

## 1. What your current results are telling you

### Current best match model

From your benchmark table:

| Model | Log Loss ↓ | Accuracy ↑ | Macro F1 ↑ | ECE ↓ |
|---|---:|---:|---:|---:|
| MatchMLP Pre-Lineup Calibrated | 1.0284 | 51.32% | 34.21% | 0.0412 |
| MatchMLP Confirmed Lineup Calibrated | 1.0515 | 52.37% | 35.67% | 0.0389 |
| LightGBM Combined | 0.9887 | 51.58% | 35.12% | — |
| Bet365 Closing Odds | 0.9708 | 53.95% | 38.91% | — |

### Key observations

#### 1. Your confirmed-lineup MLP improves accuracy, but not probability quality

Your confirmed-lineup model improves accuracy from **51.32% to 52.37%**, which is useful. However, its log loss is worse than the pre-lineup calibrated model:

- Pre-lineup calibrated log loss: **1.0284**
- Confirmed-lineup calibrated log loss: **1.0515**

That suggests the confirmed-lineup features help the model make slightly better hard predictions, but they may also introduce noise, overfitting, or miscalibrated confidence.

#### 2. LightGBM is still very competitive

LightGBM has:

- Better log loss than both neural models: **0.9887**
- Similar accuracy: **51.58%**
- Almost the same macro F1: **35.12%**

For tabular sports data, gradient-boosted trees often capture nonlinear interactions better than small MLPs unless the MLP is carefully regularised or combined with sequence/embedding structures.

This means your best path is probably **not “NN only”**, but a **hybrid NN + GBM + probabilistic football model ensemble**.

#### 3. The Bet365 ceiling is close but still above you

Bet365 closing odds:

- Accuracy: **53.95%**
- Macro F1: **38.91%**
- Log loss: **0.9708**

Your gap:

- Accuracy gap: **1.58 percentage points**
- Macro F1 gap: **3.24 points**
- Log loss gap: **0.058–0.081**

That gap is meaningful but not enormous. However, closing odds are a very strong market benchmark. Be cautious about claiming “beating the market” unless you are using a strictly pre-market or opening-odds setup.

#### 4. Macro F1 is likely being hurt by draw prediction

Your label distribution:

| Outcome | Frequency |
|---|---:|
| Home win | 43.21% |
| Draw | 22.79% |
| Away win | 34.00% |

Draws are:

- Less frequent
- Harder to predict
- Usually the lowest-F1 class
- Very important for macro F1

If your model is mostly choosing home/away and rarely predicting draws, macro F1 will suffer.

You should check per-class precision/recall. I would expect draw recall to be the weakest point.

---

## 2. Important conceptual point: calibration alone will not improve accuracy or F1

You used temperature scaling and improved ECE significantly:

- ECE before: **0.0821**
- ECE after: **0.0412**
- ECE reduction: **−49.8%**

That is excellent for probability quality.

But temperature scaling with `T > 1` only softens the softmax. It does **not** change the argmax:

```text
argmax(softmax(z)) == argmax(softmax(z / T))
```

Therefore, temperature scaling alone cannot improve:

- Accuracy
- Macro F1
- Hard classification decisions

It improves calibration, log loss, and reliability, but not the chosen class.

To improve accuracy/F1, you need one or more of:

1. Better probability ranking  
2. Better decision thresholds  
3. Better class weighting  
4. Better features for draws/close matches  
5. Better ensemble diversity  
6. Better temporal/lineup modelling  

---

# 3. Highest-impact improvements

## 3.1 Optimise class weights and decision thresholds

Your current loss is likely standard cross-entropy:

```python
L = CrossEntropyLoss(logits, y)
```

But macro F1 is not directly optimised by cross-entropy. Cross-entropy optimises probability quality, not necessarily the hard decision rule.

### A. Use class-weighted cross-entropy

Given class frequencies:

- Home: 43.21%
- Draw: 22.79%
- Away: 34.00%

A reasonable starting inverse-frequency weight is approximately:

| Class | Frequency | Approx. weight |
|---|---:|---:|
| Home | 43.21% | 0.77 |
| Draw | 22.79% | 1.46 |
| Away | 34.00% | 0.98 |

In PyTorch:

```python
class_weights = torch.tensor([0.77, 1.46, 0.98], dtype=torch.float32)
loss_fn = nn.CrossEntropyLoss(weight=class_weights)
```

Then tune the draw weight. I would search something like:

```text
draw_weight in [1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2]
```

Be careful: increasing the draw weight can improve macro F1 but may reduce accuracy if the model predicts too many draws.

### B. Use focal loss if the model is overconfident on easy outcomes

Focal loss can help focus on harder examples:

```text
FL(p_t) = -alpha_t * (1 - p_t)^gamma * log(p_t)
```

Try:

```text
gamma = 1.0 or 2.0
```

But focal loss can hurt calibration, so recalibrate afterwards.

### C. Tune decision thresholds for macro F1

After producing probabilities:

```text
P(H), P(D), P(A)
```

do not necessarily use:

```python
pred = argmax(probs)
```

Instead, use class-specific decision scales:

```python
adjusted_probs = probs * [s_H, s_D, s_A]
pred = argmax(adjusted_probs)
```

Optimise `s_H`, `s_D`, `s_A` on validation folds only.

For macro F1, the draw scale is usually the most important:

```python
pred = argmax(probs * [1.0, draw_scale, 1.0])
```

Search:

```text
draw_scale in [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.5]
```

This can improve macro F1 without retraining the model.

But you must evaluate both:

- Accuracy
- Macro F1
- Log loss/Brier as guardrails

A good validation objective could be:

```text
score = 0.5 * accuracy + 0.5 * macro_f1
```

or:

```text
score = macro_f1 - lambda * max(0, baseline_accuracy - accuracy)
```

---

## 3.2 Build an ensemble

Your results suggest no single model dominates everything:

| Model type | Strength |
|---|---|
| MatchMLP | Good accuracy with confirmed lineups |
| LightGBM | Better log loss, strong tabular interactions |
| Dynamic Elo | Strong simple baseline |
| Logistic Regression | Useful linear calibration |
| Poisson/Dixon-Coles | Better scoreline/draw structure |

A calibrated ensemble will likely beat any single model.

### Recommended ensemble members

1. MatchMLP pre-lineup  
2. MatchMLP confirmed-lineup  
3. LightGBM  
4. XGBoost  
5. Logistic regression on core features  
6. Dynamic Elo model  
7. Dixon-Coles / Poisson scoreline model  

### How to combine

Start simple:

```text
P_ensemble = weighted average of calibrated model probabilities
```

Example:

```text
P_final = 0.35 * P_LGBM + 0.30 * P_MLP + 0.20 * P_DixonColes + 0.15 * P_Elo
```

Then optimise weights on validation.

Better: use stacking.

For each walk-forward fold:

1. Train base models on training folds  
2. Predict validation fold  
3. Store out-of-fold probabilities  
4. Train a meta-model on those probabilities  

Meta-model can be:

- Logistic regression
- Ridge classifier
- LightGBM with strong regularisation

Important: the meta-model must be trained only on out-of-fold predictions, not in-sample predictions.

### Calibrate the ensemble

After ensembling, calibrate again:

- Temperature scaling
- Vector scaling
- Beta calibration
- Isotonic regression, if enough validation data

For three classes, vector scaling or class-specific calibration is often better than temperature scaling.

---

## 3.3 Improve draw prediction explicitly

Draws are probably your main macro-F1 bottleneck.

Draws are more likely when:

- Teams are close in quality
- Expected goal difference is near zero
- Expected total goals are low
- Defensive strength is high
- Attack quality is low
- Match stakes are high
- Teams are risk-averse
- Recent scoring form is poor
- Fixture congestion causes low intensity

Your current features contain many useful signals, but you should add explicit “draw pressure” features.

### Useful draw-related features

#### 1. Closeness features

```text
abs(elo_diff)
elo_diff^2
exp(-abs(elo_diff) / 100)
```

The last one gives a “closeness score”:

```text
close_match_score = exp(-abs(elo_diff) / 100)
```

Higher when teams are evenly matched.

#### 2. Expected goal closeness

```text
abs(xg_diff_form_last_5)
home_xg_for_last_5 - away_xg_against_last_5
away_xg_for_last_5 - home_xg_against_last_5
```

Then create:

```text
expected_margin = f(elo_diff, xg_diff_form_last_5)
close_expected_margin = exp(-abs(expected_margin))
```

#### 3. Low-scoring pressure

```text
expected_total_goals = f(home_attack_score, away_attack_score,
                         home_defense_score, away_defense_score,
                         xg_for_last_5, xg_against_last_5)
```

Then:

```text
low_scoring_score = exp(-expected_total_goals)
draw_pressure = close_expected_margin * low_scoring_score
```

This is not a magic feature, but it encodes the intuition that low-scoring close games produce more draws.

#### 4. Defensive solidity

```text
home_defense_score + away_defense_score
min(home_attack_score, away_attack_score)
home_clean_sheets_last_5 + away_clean_sheets_last_5
```

#### 5. Historical draw tendency

Use leak-free expanding target encoding:

```text
team_draw_rate_expanding
referee_draw_rate_expanding
season_draw_rate_expanding
```

Important: only use information before the match. Use Bayesian shrinkage because draw rates are noisy.

Example:

```text
team_draw_rate_shrunk =
    (team_draws + alpha * league_draw_rate) /
    (team_matches + alpha)
```

Try `alpha = 10` to `30`.

#### 6. Match stakes

Draws can increase when both teams benefit from avoiding defeat:

- Late-season relegation battles
- Two teams close to the relegation zone
- European qualification races
- Derby matches
- Cup fatigue / rotation

You can create:

```text
relegation_pressure_home
relegation_pressure_away
title_race_pressure
european_race_pressure
combined_stakes_score
```

Use league table position and points before the match.

---

## 3.4 Add a scoreline-based model: Poisson / Dixon-Coles / Skellam

Your current model predicts H/D/A directly and also predicts goal difference with a Huber head. That is reasonable, but football outcomes are generated by goals. A probabilistic scoreline model can improve draw estimation.

### Basic idea

Model expected goals:

```text
lambda_home = expected home goals
lambda_away = expected away goals
```

Then derive:

```text
P(H), P(D), P(A)
```

from a score matrix.

A Poisson model gives:

```text
P(home_goals = i) = Poisson(i | lambda_home)
P(away_goals = j) = Poisson(j | lambda_away)
P(i, j) = P(i) * P(j)
```

Then:

```text
P(H) = sum_{i > j} P(i, j)
P(D) = sum_{i = j} P(i, j)
P(A) = sum_{i < j} P(i, j)
```

### Why Dixon-Coles?

Standard Poisson often underestimates low-scoring draws, especially 0-0 and 1-1. Dixon-Coles adds a correction for low scores.

This can improve draw probabilities.

### How to use it

Use it in three ways:

1. As a standalone model  
2. As features for MatchMLP/LightGBM  
3. As an ensemble member  

Useful features from this model:

```text
poisson_home_prob
poisson_draw_prob
poisson_away_prob
expected_home_goals
expected_away_goals
expected_total_goals
expected_goal_difference
draw_inflated_prob
most_likely_scoreline_prob
```

This is one of the most natural ways to improve macro F1.

---

# 4. Improve feature engineering

Your data dictionary is already rich. But some features are likely underused or can be improved.

---

## 4.1 Move from fixed “last 5” windows to decay-weighted ratings

You currently use many `last_5` features:

```text
points_last_5
xg_for_last_5
xg_against_last_5
shots_for_last_5
venue_points_last_5
```

This is good, but fixed windows are noisy.

Try exponential decay weighting:

```text
weight_i = exp(-lambda * age_i)
```

where `age_i` is matches ago.

Then compute:

```text
decay_points = sum(weight_i * points_i) / sum(weight_i)
decay_xg_for = sum(weight_i * xg_i) / sum(weight_i)
```

Tune half-life:

```text
half_life = 3, 5, 7, 10 matches
```

This usually gives more stable team strength estimates.

---

## 4.2 Use opponent-adjusted ratings more systematically

You already have:

```text
schedule_adjusted_xg_last_5
schedule_adjusted_perf_last_5
opp_defense_xga_last_5
opp_attack_xg_last_5
```

This is good.

But you can build more explicit attack/defense ratings:

```text
team_attack_rating
team_defense_rating
home_attack_rating
away_defense_rating
```

A simple recursive rating system can help:

```text
attack_rating_team =
    weighted average of xG created against opponent defense

defense_rating_team =
    weighted average of xG conceded against opponent attack
```

Then create matchup features:

```text
home_attack_vs_away_defense
away_attack_vs_home_defense
attack_defense_margin_home
attack_defense_margin_away
```

You already have `attack_vs_defense_home_edge`, but you can improve it by using decay-weighted and opponent-adjusted ratings instead of simple aggregations.

---

## 4.3 Improve Expected XI features

Your ablation shows Expected XI features help:

| Feature Set | Accuracy |
|---|---:|
| Team-only | 49.21% |
| Combined Team + Expected XI | 51.58% |

That is a **+2.37 percentage point** gain, which is large in football prediction.

So improving Expected XI modelling is one of your best levers.

### What to improve

For each predicted starter:

```text
predicted_minutes
predicted_performance_score
predicted_goal_involvement_prob
predicted_xg
predicted_xa
predicted_defensive_contribution
availability_prob
```

Then aggregate by team:

```text
expected_attack_score = sum(predicted attacker impact)
expected_defense_score = sum(predicted defender/GK impact)
expected_creativity_score = sum(predicted midfield impact)
expected_set_piece_score = sum(predicted set-piece impact)
```

Also include uncertainty:

```text
lineup_uncertainty_score
expected_minutes_variance
starter_probability_entropy
injury_doubt_score
suspension_risk_score
```

A lineup with high uncertainty should probably have less confident match predictions.

---

## 4.4 Use PlayerMLP predictions as match features

Your PlayerMLP predicts:

- Performance score
- Expected minutes
- Goal involvement probability

These should not remain isolated. They can feed into the match model.

Example player-level predictions:

```text
P(player starts)
expected_minutes
expected_performance
expected_xg
expected_xa
expected_goal_involvement
```

Aggregate to team level:

```text
sum_expected_performance
mean_expected_performance_top_11
expected_attacking_output
expected_defensive_stability
expected_bench_impact
expected_squad_depth
```

Then feed those into MatchMLP/LightGBM.

This creates a useful hierarchy:

```text
PlayerMLP predictions
        ↓
Expected XI aggregation
        ↓
Match outcome model
```

This is probably one of the most promising architectural improvements.

---

## 4.5 Add lineup-change and fatigue features

For confirmed-lineup models, you should not only use the lineup itself. You should also measure how different it is from recent lineups.

Useful features:

```text
number_of_changes_from_last_match
average_days_rest_for_starters
total_minutes_last_7_days
total_minutes_last_14_days
squad_rotation_score
expected_fatigue_score
number_of_missing_key_players
missing_expected_minutes_share
missing_xg_share
missing_defensive_minutes_share
```

For pre-lineup models, use predicted versions:

```text
predicted_number_of_changes
predicted_rotation_probability
predicted_missing_impact
```

These matter especially for:

- European competition weeks
- Cup weeks
- Congested fixture periods
- Relegation battlers
- Teams with thin squads

---

## 4.6 Add referee features

Your `matches` table has referee names, but I do not see referee-derived features in the match feature table.

Referees can affect:

- Cards
- Penalties
- Fouls
- Game flow
- Draw tendency
- Home bias

Use leak-free expanding referee features:

```text
referee_cards_per_match
referee_penalties_per_match
referee_fouls_per_match
referee_draw_rate
referee_home_win_rate
referee_away_win_rate
```

Apply shrinkage because referees have limited matches:

```text
referee_stat_shrunk =
    (referee_stat_count + alpha * league_average) /
    (referee_matches + alpha)
```

This may not be a huge accuracy driver, but it can improve calibration and draw modelling.

---

## 4.7 Add match-importance features

Teams do not behave the same in all matches.

Useful context features:

```text
league_position_home
league_position_away
points_per_game_season_home
points_per_game_season_away
distance_from_relegation_zone
distance_from_european_spots
title_race_pressure
end_of_season_flag
must_win_flag
derby_flag
recent_manager_change
```

Be careful with leakage: all table-based features must be computed using the table before the match.

---

## 4.8 Add interaction features

MLPs and GBMs can learn interactions, but explicit features often help.

Try:

```text
elo_diff * rest_days_diff
elo_diff * points_diff_last_5
home_attack_score * away_defense_score
away_attack_score * home_defense_score
home_creativity_score - away_creativity_score
weather_wind_kmh * long_ball_score
weather_rain * technical_score
matches_last_7_days * squad_depth_score
expected_total_goals * abs(elo_diff)
```

Especially useful:

```text
close_match_score * low_scoring_score
```

for draw prediction.

---

# 5. Architecture improvements

Your current MatchMLP is sensible:

```text
52 features → 128 → 64 → 32 → heads
GELU + BatchNorm + Dropout 0.2
Head 1: H/D/A
Head 2: goal difference
Loss = CE + 0.25 * Huber
```

This is not a bad design. But with only 1,900 match rows, it may overfit or underfit depending on regularisation.

---

## 5.1 Try a residual MLP

Residual connections can help gradient flow and stabilise training:

```text
x → Linear → Norm → GELU → Dropout → Linear → + x
```

Example:

```text
52 → 128
128 residual block → 128
128 → 64
64 residual block → 64
64 → 32
32 → heads
```

This may improve generalisation compared with a plain bottleneck.

---

## 5.2 Replace BatchNorm with LayerNorm or GroupNorm

BatchNorm can be unstable on small tabular datasets, especially with small batch sizes.

Try:

```text
LayerNorm
```

or:

```text
GroupNorm
```

Compare against BatchNorm using walk-forward validation.

---

## 5.3 Tune the multi-task loss weight

Current loss:

```text
L = L_CE + 0.25 * L_Huber
```

The goal-difference head may help, but it can also interfere with match classification.

Try:

```text
L = L_CE + w_gd * L_Huber
```

Search:

```text
w_gd in [0.0, 0.05, 0.1, 0.25, 0.5, 1.0]
```

Also try adding:

```text
w_total_goals * L_total_goals
w_over_2_5 * L_over_2_5
```

Because total goals are useful for draw modelling.

Example:

```text
L =
    L_CE
  + w_gd * Huber(goal_difference)
  + w_total * Huber(total_goals)
  + w_o25 * BCE(over_2_5)
```

Tune weights on validation macro F1 and log loss.

---

## 5.4 Consider separate trunks for classification and regression

Your shared bottleneck forces all tasks to use the same 32-dimensional latent vector.

This can be good for regularisation, but it can also cause task conflict.

Try:

```text
shared trunk → 64
    branch classification → 32 → H/D/A
    branch regression → 32 → goal difference
```

Or even separate trunks:

```text
features → classification trunk → H/D/A
features → regression trunk → goal difference
```

If the goal-difference head is not improving classification, reduce its weight or remove it.

---

## 5.5 Use sequence modelling over team match history

Your current model compresses team history into rolling features. That is practical, but it loses temporal structure.

A better architecture could be:

```text
Last N team matches → sequence encoder → team state vector
Last N player matches → sequence encoder → player state vector
Team + player state vectors + static features → match head
```

Possible encoders:

- GRU
- LSTM
- Transformer encoder
- Temporal convolutional network

For each team, use a sequence of previous matches:

```text
opponent_id
home/away
xG for
xG against
goals for
goals against
shots for
shots against
rest days
rotation
result
performance score
```

Then encode:

```text
team_sequence → hidden state → team strength vector
```

This can capture form dynamics better than fixed last-5 averages.

But be careful: 1,900 matches is small. Use strong regularisation and compare against simple baselines.

---

## 5.6 Use player embeddings carefully

You have 577 players and 55,174 player-match logs. That is enough to learn useful player representations.

Possible embeddings:

```text
player_id embedding
team_id embedding
opponent_id embedding
position_group embedding
role_group embedding
```

But with only 27 teams and 5 seasons, team embeddings can overfit. Use regularisation, shrinkage, or initialise from Elo/market value.

A safer approach:

1. Train PlayerMLP to predict player performance/minutes  
2. Extract learned player representations  
3. Freeze or lightly fine-tune them in the match model  

This lets the match model benefit from player-level learning without overfitting match outcomes too aggressively.

---

# 6. Leakage and validation checks

This is critical. Many football models look good because of subtle leakage.

---

## 6.1 Do not use closing odds if benchmarking against closing odds

Your `match_features` table includes:

```text
home_odds
draw_odds
away_odds
implied_home_prob
implied_draw_prob
implied_away_prob
```

If these are Bet365 closing odds, and your model uses them as features, then you cannot fairly compare your model against Bet365 closing odds.

You would be using the benchmark as an input.

Use odds features only if your task is:

- Predicting after odds are available
- Finding value against opening odds
- Beating closing odds with earlier information
- Market-aware prediction

For a pure pre-match public-information benchmark, exclude:

```text
home_odds
draw_odds
away_odds
implied_home_prob
implied_draw_prob
implied_away_prob
over_2_5_odds
under_2_5_odds
```

---

## 6.2 Check `is_starter` leakage

Your PlayerMLP diagram shows an input:

```text
is_starter (dummy)
```

You need to be very clear about what this means.

If `is_starter` is the actual starter flag for that match, then PlayerMLP is not making a fully pre-lineup prediction.

For pre-lineup prediction, you should use:

```text
predicted_starter_probability
historical_start_rate
recent_minutes
availability
rotation risk
```

Not:

```text
actual_is_starter
```

For confirmed-lineup prediction, actual starter status is fine, but then the model is post-lineup.

---

## 6.3 Check Expected XI leakage

Expected XI features must be constructed using information available before the match.

Do not use:

- Actual minutes played
- Actual starters
- Actual injuries revealed after prediction time
- Actual lineups if predicting pre-lineup
- Future player availability
- Post-match ratings

Expected XI should be based on:

- Recent starts
- Predicted minutes
- Injury/suspension status before match
- Rotation risk
- Historical role
- Team news timestamp, if available

---

## 6.4 Ensure target labels are not features

Your `player_features` table includes targets joined from `player_labels`:

```text
plays_label
minutes_label
performance_label
goal_involvement_label
high_performance_label
```

Make sure these are not accidentally used as model inputs.

Similarly, match labels:

```text
result_label
goal_difference_label
total_goals_label
over_2_5_label
```

must not appear in feature matrices.

---

## 6.5 Use walk-forward hyperparameter tuning

Your validation strategy is correct: expanding chronological folds.

Keep doing that.

Important:

- Fit scalers only on training data
- Fit calibration only on validation data
- Tune thresholds only on validation data
- Keep 2024/25 untouched until final evaluation
- Do not repeatedly test on 2024/25 and select the best result

With only 380 test matches, accuracy differences can be noise.

Approximate standard error for accuracy on 380 matches:

```text
sqrt(p * (1-p) / n)
≈ sqrt(0.52 * 0.48 / 380)
≈ 0.0256
```

95% confidence interval is roughly ±5 percentage points.

So a 1–2 point accuracy improvement may not be statistically meaningful unless validated across folds and seasons.

---

# 7. Specific recommendations for accuracy

To improve accuracy specifically:

## 7.1 Use a stronger ensemble

Accuracy usually benefits from combining models with different errors.

Best candidates:

```text
MatchMLP + LightGBM + Dixon-Coles + Elo
```

The ensemble should be calibrated before thresholding.

---

## 7.2 Improve confirmed-lineup modelling

Confirmed lineups improved accuracy by about 1 point. To get more from them, add:

```text
actual starting XI strength
actual formation
actual number of changes
actual average minutes played together
actual missing key players
actual bench strength
actual set-piece takers
actual defensive line continuity
```

Your current confirmed-lineup model may not be fully exploiting the lineup information.

---

## 7.3 Reduce noisy features

Some features may add noise, especially with only 1,900 matches.

Check feature importance and validation ablations for:

```text
weather_temp_c
weather_rain
weather_wind_kmh
attendance
squad_market_value
set_piece_score
```

Weather often has weak direct predictive power unless interacting with team style.

Try feature-selection methods:

- Permutation importance
- SHAP values
- Walk-forward ablation
- Grouped feature removal

---

## 7.4 Use probability averaging with confidence guardrails

If the ensemble is uncertain, it may be better to avoid rare draw predictions unless the draw probability is high.

For accuracy, a useful rule can be:

```text
Predict draw only if P(D) > threshold_draw
otherwise predict argmax of P(H), P(A)
```

This can be tuned on validation.

---

# 8. Specific recommendations for macro F1

Macro F1 requires decent performance on all classes, especially draws.

## 8.1 Increase draw recall carefully

If draw recall is low, increase:

```text
draw class weight
draw decision scale
draw probability bonus
```

But monitor draw precision. If precision collapses, macro F1 can also fall.

---

## 8.2 Use macro-F1-oriented validation

Do not only monitor:

```text
accuracy
log loss
ECE
```

Add:

```text
macro F1
per-class F1
draw precision
draw recall
home precision/recall
away precision/recall
```

Use average validation macro F1 across folds, not just one fold.

---

## 8.3 Consider a draw-specific secondary model

One useful structure is:

```text
Stage 1: predict H/D/A probabilities
Stage 2: predict P(draw | close match)
Stage 3: combine
```

Or train three binary models:

```text
Home vs Not Home
Draw vs Not Draw
Away vs Not Away
```

Then combine probabilities.

This can sometimes help rare classes, but it needs careful calibration.

---

## 8.4 Use goal-difference uncertainty

Your current goal-difference head predicts a scalar:

```text
ĜD
```

But draws are more likely when the predicted goal difference is close to zero and uncertainty is high.

Instead of predicting only the mean goal difference, predict:

```text
mean_gd
std_gd
```

Then:

```text
P(draw) increases when |mean_gd| is small and std_gd is large
```

This can be implemented with a heteroscedastic regression head:

```text
Head 2a: μ_gd
Head 2b: log σ_gd
Loss: Gaussian NLL or Huber + variance regularisation
```

Or use quantile regression:

```text
GD_q10
GD_q50
GD_q90
```

If the interval around zero is wide, draw probability should increase.

---

# 9. Recommended experiment roadmap

Here is the order I would follow.

---

## Phase 0: Diagnostic

Do this first.

### 1. Produce per-class metrics

For your best model:

```text
Home precision/recall/F1
Draw precision/recall/F1
Away precision/recall/F1
```

### 2. Produce confusion matrix

Look specifically at:

- How many true draws are predicted as home wins?
- How many true draws are predicted as away wins?
- How many predicted draws are wrong?
- Are errors concentrated in close matches?

### 3. Segment performance

Evaluate performance by:

```text
abs(elo_diff) bins
expected total goals bins
odds favourite strength
matchweek ranges
seasons
confirmed vs unconfirmed lineup changes
```

You may find the model is poor only in a specific segment, such as close low-scoring matches.

---

## Phase 1: Fast wins

These require minimal architectural changes.

### Experiment 1: Class-weighted cross-entropy

Train MatchMLP with draw-weighted CE.

Search:

```text
draw_weight = [1.0, 1.2, 1.4, 1.6, 1.8, 2.0]
```

Evaluate:

```text
accuracy
macro F1
draw F1
log loss
ECE
```

### Experiment 2: Decision threshold tuning

Using validation probabilities:

```text
pred = argmax(P * [1, draw_scale, 1])
```

Search:

```text
draw_scale = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.5]
```

This may improve macro F1 immediately.

### Experiment 3: Ensemble MatchMLP + LightGBM

Average calibrated probabilities:

```text
P_final = α * P_MLP + (1-α) * P_LGBM
```

Search:

```text
α = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
```

Then recalibrate.

This is probably your highest-probability improvement.

---

## Phase 2: Draw and scoreline modelling

### Experiment 4: Add Dixon-Coles model

Build a lightweight Dixon-Coles model using:

```text
team attack ratings
team defense ratings
home advantage
low-score draw correction
```

Use its probabilities as:

1. Ensemble input  
2. Feature input  

### Experiment 5: Add draw-pressure features

Add:

```text
abs(elo_diff)
elo_diff^2
close_match_score
expected_total_goals
low_scoring_score
draw_pressure
team_draw_rate_shrunk
referee_draw_rate_shrunk
```

Retrain LightGBM and MatchMLP.

### Experiment 6: Add total-goals auxiliary head

Train MatchMLP with:

```text
L =
  L_CE
+ w_gd * Huber(goal_difference)
+ w_total * Huber(total_goals)
+ w_o25 * BCE(over_2_5)
```

Tune weights.

This may improve draw probabilities because draws are related to low-scoring close matches.

---

## Phase 3: Better lineup and temporal modelling

### Experiment 7: Use PlayerMLP outputs as match features

Generate pre-match player predictions:

```text
expected_minutes
expected_performance
goal_involvement_prob
```

Aggregate by team and feed into match model.

Features:

```text
sum_expected_performance_top_11
expected_attack_score
expected_defense_score
expected_creativity_score
expected_bench_impact
lineup_uncertainty
missing_expected_minutes_share
```

### Experiment 8: Add sequence encoder

For each team, encode last N matches:

```text
N = 5, 8, 10
```

Use:

- GRU
- LSTM
- Transformer encoder

Compare against your current rolling-feature model.

### Experiment 9: Build a dedicated confirmed-lineup model

If confirmed lineups are available at prediction time, build a model specifically for that setting.

Use:

```text
actual starters
actual formation
actual changes
actual missing players
actual bench strength
actual minutes fatigue
actual set-piece takers
```

Do not simply replace pre-lineup Expected XI features with confirmed lineup features. Design a separate feature set for the confirmed-lineup regime.

---

# 10. Practical target improvements

Be realistic. Football is noisy and closing odds are strong.

Potential improvements, roughly:

| Improvement | Expected impact |
|---|---|
| Class weighting + threshold tuning | +1 to +3 macro F1, small accuracy change |
| Ensemble NN + LightGBM + Elo | +0.5 to +1.5 accuracy, +1 to +2 macro F1 |
| Dixon-Coles/Poisson features | +0.5 to +1.5 macro F1, better log loss |
| Better Expected XI aggregation | +0.5 to +1.5 accuracy |
| Sequence modelling | +0.5 to +2 accuracy if regularised well |
| Better draw features | +1 to +3 macro F1 |

These are not guarantees, but they are plausible directions given your current benchmark.

---

# 11. What I would do first if I wanted the fastest improvement

If you want the fastest improvement in both accuracy and macro F1, do these five things first:

## 1. Compute per-class F1 and confusion matrix

Find out whether draw recall is the issue.

## 2. Add class weighting

Start with:

```text
Home: 0.77
Draw: 1.46
Away: 0.98
```

Then tune draw weight.

## 3. Tune draw decision scale

Use validation only:

```python
pred = argmax(probabilities * [1.0, draw_scale, 1.0])
```

## 4. Ensemble MatchMLP with LightGBM

Use calibrated probabilities.

## 5. Add a Dixon-Coles/Poisson model

Use its probabilities as features and ensemble inputs.

That combination alone should probably close a large part of the gap to your current Bet365 benchmark.

---

# 12. Final recommended architecture

I would move from this:

```text
Features → MatchMLP → H/D/A + GD
```

to this:

```text
Historical team sequences
Historical player sequences
Availability/injury data
Expected/confirmed lineup
Match context
        ↓
Feature engineering
        ↓
PlayerMLP
        ↓
Expected lineup aggregation
        ↓
Match features
        ↓
Multiple base models:
  - MatchMLP
  - LightGBM
  - Logistic/Elo
  - Dixon-Coles
        ↓
Calibration
        ↓
Stacking / weighted ensemble
        ↓
Decision threshold optimisation
        ↓
Final H/D/A prediction + fair odds
```

This gives you:

- Better temporal modelling
- Better player-to-match aggregation
- Better draw modelling
- Better calibration
- Better hard decisions
- More robust generalisation

---

## Bottom line

Your model is already solid. The biggest improvements are likely to come from:

1. **Macro-F1-aware training and inference**
   - class weights
   - focal loss
   - draw threshold tuning

2. **Ensembling**
   - MatchMLP
   - LightGBM
   - Elo/logistic
   - Dixon-Coles/Poisson

3. **Explicit draw modelling**
   - closeness features
   - low expected goals
   - defensive strength
   - scoreline models
   - goal-difference uncertainty

4. **Better lineup and player aggregation**
   - predicted minutes
   - player impact scores
   - lineup uncertainty
   - missing-player impact
   - rotation/fatigue

5. **Strict leakage control**
   - no closing odds in odds benchmark
   - no actual starter flag in pre-lineup models
   - no future information
   - walk-forward calibration and thresholding

If you implement those carefully, you should be able to close much of the gap to the Bet365 benchmark, especially in macro F1, while maintaining honest evaluation.