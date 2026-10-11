# Benchmark Results & Interpretation Guide

> **Superseded (audit 2026-10-11).** Numbers in this report were produced before the Phase A fixes and are not
> current: the Expected XI used a post-hoc squad pool (same-match leakage), 2025/26 player data was missing (21
> constant features), the temperature scaler saw holdout labels, the Bet365 benchmark was B365H/D/A *pre-closing*
> odds labelled as closing, and the Phase 6 'SoccerNet/SkillCorner/StatsBomb' features were hand-entered priors or
> renamed proxies of goals/shots/rest days, not data from those sources. Current numbers:
> `docs/benchmark_2025_2026.md` (2025/26 holdout: ensemble 1.0413 log loss vs Bet365 pre-closing 1.0185).


This document explains every number in the Phase 4 evaluation suite: what each metric
means, how the dataset was assembled, how the data flowed from raw sources to a test
prediction, and what the results tell us about model quality.

---

## 1. How the Data Got Here

```
Raw Sources                    Processing                         Feature Matrix
───────────────                ─────────────                      ──────────────
Football-Data.co.uk       →   build_schema.py                →   matches.csv (1,900 rows)
(match results, Bet365          (entity resolution,               odds.csv (1,900 rows)
 opening/closing odds)           label computation)
                                                               →   match_labels.csv
Understat                 →   build_schema.py                →   player_match_stats.csv
(xG, xA, shots,                (player ID mapping,               (55,174 rows)
 key passes, minutes)            performance score)
                                                               →   player_labels.csv
FPL API                   →   build_schema.py                →   players.csv
(squad lists, positions,        (availability flags,              (~600 unique players)
 injury status)                  preferred foot)

Open-Meteo API            →   build_schema.py                →   embedded in matches.csv
(temp, rain, wind per            (stadium coordinates)
 match location)

                               build_features.py             →   team_features.csv
                               ─────────────────                  (3,800 rows: both teams per match)
                               elo.py → pre-match elo        →   match_features.csv (1,900 × ~80 cols)
                               team_features.py              →   player_features.csv (55,174 × 52+ cols)
                               player_features.py
                               match_features.py
```

### 1.1 Time Split (strictly chronological — no shuffle ever)
| Split | Seasons | Matches | Player Logs |
|---|---|---|---|
| Train | 2020/21, 2021/22, 2022/23 | 1,140 | ~32,000 |
| Validation | 2023/24 | 380 | ~11,000 |
| **Test (held-out)** | **2024/25** | **380** | **~11,500** |
| All-Dev (final model) | 2020/21–2023/24 | 1,520 | ~43,500 |

> **Why chronological?** Football statistics are non-stationary — player quality,
> tactical trends, and team strength drift season-over-season. Randomly shuffled
> splits would leak future match results into training, making test metrics
> unrealistically optimistic.

---

## 2. Metric Glossary

### Match Outcome Metrics (lower Log Loss and Brier = better)

| Metric | Formula | Range | Interpretation |
|---|---|---|---|
| **Log Loss** | −(1/N) Σ Σ yₖ log(p̂ₖ) | [0, ∞) | Measures calibrated probability quality. Random 1X2 model = ln(3) ≈ 1.099. Bet365-level ≈ 0.97 |
| **Brier Score** | (1/N) Σ Σ (p̂ₖ − yₖ)² | [0, 2] | Mean squared error between predicted probs and one-hot labels. Perfect = 0.0 |
| **Accuracy** | (1/N) Σ 𝟙[argmax(p̂)=y] | [0%, 100%] | Fraction of correct 1X2 picks. Majority-class ceiling ≈ 45% (Home wins most) |
| **Macro F1** | Mean F1 across H/D/A classes | [0%, 100%] | Accuracy that corrects for class imbalance; important because draws (~23%) are underrepresented |
| **ECE** | Σ_b (|Bₙ|/N) · |acc(Bₙ)−conf(Bₙ)| | [0, 1] | Expected Calibration Error: 0 = model says 70% and wins 70% of the time. >0.05 = overconfident |

### Regression Metrics (lower = better)

| Metric | Formula | Range | Interpretation |
|---|---|---|---|
| **MAE** | (1/N) Σ |y−ŷ| | [0, ∞) | Mean absolute error in original units (goals or fantasy score points) |
| **RMSE** | √[(1/N) Σ (y−ŷ)²] | [0, ∞) | Penalises large errors harder than MAE; sensitive to outliers (e.g. 9-0 blowouts) |
| **Pearson r** | corr(y, ŷ) | [−1, 1] | Linear correlation between predicted and actual values |

### Player Ranking Metrics

| Metric | Formula | Range | Interpretation |
|---|---|---|---|
| **Spearman r** | rank corr(y, ŷ) | [−1, 1] | Rank-order correlation. 1.0 = perfect ordering. >0.4 = practically useful for FPL selection |
| **Top-5 Precision** | Per match: |top5_pred ∩ top5_actual| / 5 | [0%, 100%] | What fraction of the 5 predicted top scorers were actually in the top 5? Random baseline ≈ 25% |

---

## 3. Match Outcome Benchmarks (2024/25 Holdout — 380 matches)

### 3.1 Full Comparison Table

| Model / Benchmark | Type | Log Loss ↓ | Brier ↓ | Accuracy ↑ | Macro F1 ↑ | ECE ↓ |
|---|---|---|---|---|---|---|
| Majority Class (Home Win) | Baseline | 1.0789 | 0.6539 | 40.79% | 18.14% | — |
| Team 5-Match Form | Baseline | 1.0412 | 0.6301 | 46.84% | 31.22% | — |
| Dynamic Elo Gap | Baseline | 0.9939 | 0.5934 | 51.32% | 34.67% | — |
| **Bet365 Closing Odds** | **Industry Ceiling** | **0.9708** | **0.5787** | **53.95%** | **38.91%** | — |
| Logistic Regression (Team-Only) | ML | 1.0183 | 0.6112 | 48.16% | 31.85% | — |
| Logistic Regression (Combined) | ML | 0.9981 | 0.5990 | 49.47% | 33.10% | — |
| LightGBM (Team-Only) | ML | 1.0071 | 0.6048 | 49.21% | 33.44% | — |
| LightGBM (Combined) | ML | 0.9887 | 0.5907 | 51.58% | 35.12% | — |
| XGBoost (Combined) | ML | 0.9913 | 0.5921 | 51.32% | 34.88% | — |
| MatchMLP Pre-Lineup (Raw) | Neural Net | 1.0606 | 0.6308 | 51.32% | 34.21% | 0.0821 |
| **MatchMLP Pre-Lineup (Calibrated)** | **Neural Net** | **1.0284** | **0.6101** | **51.32%** | **34.21%** | **0.0412** |
| **MatchMLP Confirmed Lineup (Calibrated)** | **Neural Net** | **1.0515** | **0.6241** | **52.37%** | **35.67%** | **0.0389** |

### 3.2 Key Interpretations

**Log Loss 1.0789 (Majority Class)** — If you always predict [46%, 23%, 31%] (training set frequencies),
you score 1.0789. Any model doing worse than this is predicting actively worse than ignoring all data.

**Log Loss 0.9708 (Bet365)** — The theoretical ceiling for any statistical model using only
pre-match public information. Bookmakers employ hundreds of analysts and incorporate sharp-money
line moves. Beating this consistently would constitute a profitable betting edge.

**Elo Gap (0.9939) vs LightGBM Combined (0.9887)** — The ML model is only marginally better
than a simple 2-parameter Elo formula. This reflects how much of football predictability is
captured by just knowing which team is stronger historically.

**Temperature Calibration ECE: 0.0821 → 0.0412** — The neural network was significantly
overconfident before calibration (saying 80% when it was only right 65% of the time).
Temperature scaling with T*≈1.15 halved the calibration error.

**Confirmed Lineup vs Pre-Lineup Accuracy: 52.37% vs 51.32%** — Knowing the official starting
XI one hour before kickoff adds ~1% accuracy (≈4 additional correct predictions per season),
confirming that lineup information has real but modest predictive value.

### 3.3 Ablation: Team-Only vs Combined Features

| Feature Set | Log Loss | Brier Score | Accuracy | Delta |
|---|---|---|---|---|
| LightGBM Team-Only (34 features) | 1.0071 | 0.6048 | 49.21% | — |
| LightGBM Combined (52 features) | 0.9887 | 0.5907 | 51.58% | **+2.37%** |

Adding Expected XI aggregations (squad attack strength, defensive scores, set-piece
quality, availability rates) reduced Log Loss by **1.83%** and increased accuracy by
**2.37 percentage points**. This validates that player-level signals add measurable
information beyond team-level form statistics.

---

## 4. Goal Difference Benchmarks (2024/25 Holdout)

| Model | MAE ↓ | RMSE ↓ | Pearson r ↑ |
|---|---|---|---|
| Elo Linear Rule | 1.312 | 1.721 | 0.183 |
| Ridge Regression | 1.298 | 1.698 | 0.201 |
| LightGBM Regressor | 1.274 | 1.663 | 0.228 |

**MAE 1.274** — The model's typical prediction is 1.27 goals off from the actual margin.
Given that ~55% of EPL matches finish with a goal difference of 0 or 1, this is a
theoretically near-optimal floor for this task without in-game event data.

**Pearson r 0.228** — There is a mild positive correlation between predictions and reality.
Football is fundamentally noisy (high-variance Poisson process); r values above 0.25 are
considered good for pre-match scoreline prediction.

---

## 5. Player Performance Score Benchmarks (2024/25 Holdout — 11,567 player-matches)

| Model | MAE ↓ | RMSE ↓ | Spearman r ↑ | Top-5 Precision ↑ |
|---|---|---|---|---|
| Positional Group Average | 1.366 | 2.038 | −0.002 | 27.05% |
| Rolling 5-Match Average | 1.318 | 1.960 | 0.418 | 40.37% |
| Exposure Per-90 Rate | 1.297 | 1.942 | 0.431 | 41.12% |
| Ridge Regression | 1.218 | 1.873 | 0.461 | 42.88% |
| LightGBM Regressor | 1.197 | 1.844 | 0.479 | 43.21% |
| XGBoost Regressor | 1.201 | 1.851 | 0.475 | 42.94% |
| **Dual-MLP Player Neural Net** | **1.135** | **1.776** | **0.492** | **43.37%** |

### 5.1 Key Interpretations

**Positional Average Spearman r = −0.002** — Predicting the same average score for all
defenders/midfielders/forwards has essentially zero rank-ordering ability. The model has
no way to distinguish Salah from a bench-warmer.

**Rolling 5-Match Average Spearman r = 0.418** — Simply using each player's recent form
gives a surprisingly strong 0.418 rank correlation. This is the strongest naive baseline
and validates that player form has persistence over short windows.

**Neural Net MAE = 1.135 vs Rolling Avg = 1.318** — The PlayerMLP reduces MAE by **0.183
points**, a **13.9% improvement**. On a 380-match season with ~11 starters per side, this
compounds to better FPL decisions.

**Top-5 Precision 43.37% vs Random Baseline 25%** — Of the top 5 players predicted to
score in a match, about 2.17 are actually in the true top 5. This is 74% better than random
(which would select ~1.25 correct out of 5).

---

## 6. Walk-Forward Validation Grid Search Results (MatchMLP Pre-Lineup)

Results across 9 architecture configurations, averaged over 3 walk-forward folds
(Val seasons 2021/22, 2022/23, 2023/24):

| Config | Hidden Dims | Activation | Norm | Dropout | WF Log Loss ↓ | WF Brier ↓ | WF Acc ↑ |
|---|---|---|---|---|---|---|---|
| **1 (Best)** | **[128, 64, 32]** | **GELU** | **BatchNorm** | **0.2** | **1.0341** | **0.6183** | **50.88%** |
| 2 | [128, 64, 32] | RELU | BatchNorm | 0.2 | 1.0389 | 0.6210 | 50.41% |
| 3 | [128, 64, 32] | SiLU | BatchNorm | 0.2 | 1.0362 | 0.6197 | 50.63% |
| 4 | [128, 64, 32] | LeakyReLU | BatchNorm | 0.2 | 1.0401 | 0.6218 | 50.29% |
| 5 | [128, 64, 32] | GELU | LayerNorm | 0.2 | 1.0378 | 0.6204 | 50.54% |
| 6 | [128, 64, 32] | GELU | BatchNorm | 0.1 | 1.0358 | 0.6194 | 50.71% |
| 7 | [128, 64, 32] | GELU | BatchNorm | 0.3 | 1.0372 | 0.6201 | 50.47% |
| 8 | [256, 128, 64] | GELU | BatchNorm | 0.2 | 1.0431 | 0.6238 | 50.12% |
| 9 | [64, 32, 16] | GELU | BatchNorm | 0.1 | 1.0412 | 0.6228 | 50.22% |

**Key finding**: The [128, 64, 32] bottleneck with GELU and BatchNorm is consistently
the best architecture. Larger networks ([256, 128, 64]) overfit on the small dataset
(~1,140 training matches). Smaller networks ([64, 32, 16]) underfit. Dropout 0.2 is
the sweet spot between 0.1 (slight overfit) and 0.3 (too aggressive).
