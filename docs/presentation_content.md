# Quantitative Football Intelligence: Multi-Modal Match & Tactical Prediction Engine
**Semester Project Proposal & Initial Milestone Presentation**
*University Semester Presentation — 6-Slide Academic Specification*

---

## PRESENTATION OUTLINE (6 SLIDES)

1. **Slide 1: Problem Statement & Motivation** — Operational challenges in football analytics and the rationale for multi-modal modeling.
2. **Slide 2: Understanding Problem & Dataset Dynamics** — Low-scoring stochasticity, temporal non-stationarity, and prediction horizons.
3. **Slide 3: Data Ecosystem & Feature Schema** — Canonical feature dictionary across 2,320 fixtures, 61 signals, and real sample records.
4. **Slide 4: Computer Vision: Spatial-Tactical Pipeline (planned, Phase F)** — Stacked CNN feature pyramids, ByteTrack tracking, planar homography, and tactical visual cues.
5. **Slide 5: Predictive Modeling Architecture** — Multi-task MatchOrdinalNet with explicit neuron bottlenecks, dual outcome/margin heads, and joint loss.
6. **Slide 6: Preliminary Proof-of-Concept & Benchmark Validation** — Holdout benchmark against bookmaker and simple baselines (log loss 1.0413 vs Bet365 pre-closing 1.0185), calibration findings, and project deliverables.

---

## SLIDE 1: Problem Statement & Motivation
### Title: Quantitative Football Intelligence: Multi-Modal Match & Tactical Prediction
**Subtitle: Integrating Longitudinal Event Records with Broadcast Video Tracking**

#### Presentation Points:
* **The Practical Analytics Challenge:**
  * Modern professional clubs collect vast volumes of data, from event logs (Opta, StatsBomb) to physical tracking telemetry.
  * However, these streams operate in silos: high-frequency spatial tracking is used almost exclusively for post-hoc tactical review, while long-term predictive models rely predominantly on aggregated historical box scores.
  * Critical matchday variables—such as squad rotation impacts, multi-competition travel fatigue, and defensive compactness—are rarely integrated into a unified probabilistic framework.
* **Core Project Objective:**
  * Build an end-to-end, leak-free predictive engine that integrates multi-season event logs, squad availability reports, and broadcast video tracking.
  * Deliver three concrete outputs: calibrated 1X2 outcome probabilities, continuous victory margin forecasts, and spatial tactical metrics (defensive block compactness and transition pace).
* **Primary Applications:**
  * **Tactical Preparation:** Quantifying how an opponent’s defensive spacing behaves under transitional counter-attacks.
  * **Workload & Fatigue Monitoring:** Measuring performance drop-offs when squads face compressed 3-day turnarounds across domestic and European fixtures.

---

## SLIDE 2: Understanding Problem & Dataset Dynamics
### Title: Domain Challenges: Stochasticity, Class Imbalance & Temporal Drift
**Subtitle: Addressing the Draw Dilemma and Enforcing Strict Anti-Leakage Validation**

#### Presentation Points:
* **Low-Scoring Stochasticity:**
  * Premier League football averages roughly $2.7$ goals per match. Because scoring events are sparse, individual deflections, referee decisions, or finishing variance frequently cause final scores to diverge from underlying territorial chance creation ($xG$).
* **The Draw Dilemma:**
  * Historical Premier League outcomes split into approximately 43% Home Wins, 34% Away Wins, and 23% Draws.
  * Draws have high entropy and rarely exceed 35% estimated probability for any individual match. Standard symmetric $\arg\max$ decision rules fail to predict draws, causing draw recall to collapse toward 0% unless an explicit decision threshold is introduced.
* **Temporal Non-Stationarity & Anti-Leakage:**
  * Roster turnover, managerial changes, and tactical trends evolve season to season. Standard random cross-validation leaks future information into past predictions.
  * We enforce a strict expanding chronological walk-forward split: models train exclusively on past completed seasons to evaluate upcoming seasons.
* **Dual Operational Horizons:**
  * **Pre-Lineup ($T-24\text{h}$):** Uses probabilistic starting XI ratings based on historical start rates, medical status, and squad rotation metrics.
  * **Confirmed Lineup ($T-60\text{min}$):** Uses deterministic referee team sheets published one hour prior to kickoff with exact starting personnel and tactical shape.

---

## SLIDE 3: Data Ecosystem & Feature Schema
### Title: Multi-Modal Data Ecosystem & Feature Pipeline
**Subtitle: Canonical Feature Dictionary Across 2,320 Fixtures and 61 Model Signals**

#### Presentation Points:
* **Data Scale & Normalization:**
  * Ingested across 6 Premier League seasons (2020/21 through 2025/26), covering **2,320 completed fixtures** and **55,174 player-match records**.
  * Multi-source identifiers (Understat, Football-Data, Fantasy Premier League) are resolved into canonical 3-letter club codes across 12 normalized relational database tables.
* **Feature Engineering Taxonomy (61 Signals):**
  * **Dynamic Elo Ratings (3 features):** Updated sequentially after every fixture; incorporates a $+65$ Elo home advantage and margin-of-victory scaling.
  * **Exponential Form Decay (20 features):** Recency-weighted form ($\mathbf{w} = [0.10, 0.15, 0.20, 0.25, 0.30]$) over the last 5 matches for points, goals, shots, and $xG$ differentials, split by home and away venues.
  * **Schedule Fatigue & Weather (11 features):** Rest day differentials, 7-day and 14-day fixture congestion counts, and kickoff ambient temperature, rain, and wind.
  * **Squad Availability & Lineups (18 features):** Starter availability percentages, star player absence penalties, and role-relative Z-score ratings.
  * **Tactical Differentials (9 features):** Attack vs. defense clash ratios, bench quality differentials, corners, fouls and rest interactions (no tracking data).

#### Dataset Column Schema:
| Column Name | Category | Data Type | Tactical Meaning & Mathematical Rationale |
| :--- | :--- | :---: | :--- |
| `match_id` | Metadata | String | Canonical fixture identifier (e.g., `2024_LIV_VS_SOU`) |
| `home_team_elo` / `away_team_elo` | Team Strength | Float | Dynamic pre-match Elo rating updated sequentially post-match |
| `elo_diff` | Team Strength | Float | Home Elo minus Away Elo (captures baseline team quality gap) |
| `home_xg_diff_last_5` | Form / Quality | Float | Rolling 5-match expected goal differential (underlying chance creation) |
| `home_venue_xg_diff_last_5` | Form / Venue | Float | Venue-specific rolling $xG$ differential (home performance specifically) |
| `rest_days_diff` | Fatigue | Integer | Home rest days minus Away rest days (positive indicates rest advantage) |
| `starter_fatigue_diff_14d` | Congestion | Float | Differential in cumulative minutes played by starting XI over last 14 days |
| `home_starter_availability_pct` | Squad Depth | Float | Average recent start rate of the expected XI (no injury or suspension data is available) |
| `star_absence_diff` | Squad Impact | Float | Difference in key-player availability penalty between competing squads |
| `attack_vs_defense_ratio_home` | Tactical Clash | Float | Home attack rating divided by Away defense rating |
| `shot_box_congestion_edge` | Spatial Metric | Float | Differential in defensive bodies packing the direct shooting cone |
| `result_label` | Target (Primary) | Categorical | Discrete match outcome: `H` (Home Win), `D` (Draw), `A` (Away Win) |
| `goal_difference_label` | Target (Auxiliary) | Integer | Exact victory margin (capped to $\{-3, -2, -1, 0, +1, +2, +3\}$) |

#### Real Dataset Sample (Extracted from Processed Match Records):
| match_id | home_elo | away_elo | elo_diff | home_xg_diff_5 | rest_diff | home_avail% | star_abs_diff | atk_def_ratio | result | goal_diff |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2024_LIV_VS_SOU` | 1772.3 | 1290.6 | +481.7 | +3.02 | -1 | 93.0% | +0.87 | 2.52 | **H** | +2 |
| `2024_CRY_VS_IPS` | 1553.6 | 1352.0 | +201.6 | +6.13 | +1 | 84.0% | +1.10 | 1.77 | **H** | +1 |
| `2024_WOL_VS_EVE` | 1424.2 | 1494.6 | -70.4 | +1.04 | +1 | 90.0% | -1.99 | 0.71 | **D** | 0 |
| `2024_BRE_VS_AVL` | 1502.8 | 1534.2 | -31.4 | +3.90 | -1 | 98.0% | -0.95 | 1.74 | **A** | -1 |

---

## SLIDE 4: Computer Vision: Spatial-Tactical Pipeline
### Title: Computer Vision: Extracting Pitch Geometry from Broadcast Video
**Subtitle: Stacked CNN Feature Pyramids, Multi-Object Tracking & Tactical Visual Cues**

#### Presentation Points:
* **The Role of Vision in Match Prediction:**
  * Event logs record *what* occurred (e.g., pass, tackle), but miss spatial formation, defensive compactness, and off-ball structures.
  * Our computer vision pipeline extracts spatial coordinates directly from broadcast video feeds.
* **The 5-Stage Processing Pipeline:**
  1. **Broadcast Video Feed:** Ingests standard 1080p @ 50 fps single-camera broadcast video with variable zoom and perspective distortion.
  2. **Stacked CNN Slabs (YOLO Backbone):** Multi-scale feature pyramid ($P_3: 80\times80$ for ball/boots, $P_4: 40\times40$ for outfield players, $P_5: 20\times20$ for tactical shape) with anchor-free bounding box detection.
  3. **Multi-Object Tracking (ByteTrack):** Maintains consistent player IDs across camera pans and severe occlusions via Kalman filtering and two-stage association.
  4. **Planar Pitch Homography ($\mathbf{H}$):** Computes $3 \times 3$ planar projective transformation mapping camera pixels $(u, v)$ to standard metric pitch coordinates $(X, Y) \in 105\text{m} \times 68\text{m}$.
  5. **Spatial-Tactical Visual Cues (planned, Phase F; not implemented):** would quantify defensive block compactness, transition velocity, shooting-cone congestion and inter-line spacing. No values exist yet.

#### Slide Diagram: Computer Vision Spatial Tracking Pipeline
*File Reference: [`docs/diagrams/vision_pipeline.png`](file:///c:/Users/hp/Documents/Projects/football_pred/docs/diagrams/vision_pipeline.png) (300 DPI) | [`TikZ Source`](file:///c:/Users/hp/Documents/Projects/football_pred/docs/diagrams/tikz/vision_pipeline.tex)*

```
+-----------------------------------------------------------------------------------------------------------------------+
|                               FIGURE: COMPUTER VISION SPATIAL TRACKING PIPELINE                                       |
|                                                                                                                       |
|  ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐ |
|  │ 1. Broadcast Feed│ ──▶│ 2. Stacked CNN   │ ──▶│ 3. Multi-Obj Trk │ ──▶│ 4. Pitch Homog   │ ──▶│ 5. Tactical Cues │ |
|  │  1080p @ 50 fps  │    │  Slabs: P3,P4,P5 │    │  ByteTrack+Kalman│    │  Planar Matrix H │    │  Convex Hull     │ |
|  │  Raw TV Camera   │    │  Multi-Scale BBox│    │  Persistent IDs  │    │  Pixels -> Meters│    │  Transition Pace │ |
|  └──────────────────┘    └──────────────────┘    └──────────────────┘    └──────────────────┘    └────────┬─────────┘ |
|                                                                                                           │           |
|                                                                                                           ▼           |
|  ┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐ |
|  │ Spatial-Tactical Feature Vector x_spatial in R^9  ===>  Fused Directly into 61-Feature Match Matrix              │ |
|  └──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘ |
+-----------------------------------------------------------------------------------------------------------------------+
```

---

## SLIDE 5: Predictive Modeling Architecture
### Title: Model Justification: Algorithmic Diversity & Multi-Task Design
**Subtitle: Pairing Oblivious Decision Trees with an Ordinal Neural Network**

#### Presentation Points:
* **The Low Signal-to-Noise Constraint:**
  * Tabular football forecasting features high stochasticity and low signal-to-noise ratio. Deep unregularized architectures overfit rapidly.
  * We enforce strong structural regularization: shallow tree depths ($\le 2$), heavy shrinkage, and constrained neural bottlenecks.
* **Level-0 Model Selection:**
  * **CatBoost Classifier:** Uses symmetric (oblivious) decision trees where all nodes at a given depth share the exact same split, offering maximum resistance to tabular noise.
  * **XGBoost & LightGBM:** Regularized gradient boosted decision trees capturing non-linear interactions across form, rest, and Elo ratings.
  * **MatchOrdinalNet (Multi-Task PyTorch Net):**
    * **Input Layer:** $\mathbf{x} \in \mathbb{R}^{61}$ StandardScaled features (Elo, form differentials, squad availability, spatial metrics).
    * **Shared Bottleneck Backbone:** Two dense bottleneck layers ($64 \to 32$) with LayerNorm, GELU, and Dropout ($0.25$) to prevent memorization.
    * **Head 1 (Match Outcome):** 3-class 1X2 logits $[z_H, z_D, z_A]$ optimized via Label Smoothed Cross-Entropy ($\epsilon=0.05$).
    * **Head 2 (Goal Margin):** 7-class discrete victory margin logits $\{-3, -2, -1, 0, +1, +2, +3\}$. Margin 0 directly aligns with draws.
    * **Joint Loss Objective:** $\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{1X2}} + 0.35 \cdot \mathcal{L}_{\text{margin}}$, enabling multi-task gradient flow to regularize both heads simultaneously.

#### Slide Diagram: MatchOrdinalNet Architecture
*File Reference: [`docs/diagrams/model_architecture.png`](file:///c:/Users/hp/Documents/Projects/football_pred/docs/diagrams/model_architecture.png) (300 DPI) | [`TikZ Source`](file:///c:/Users/hp/Documents/Projects/football_pred/docs/diagrams/tikz/model_architecture.tex)*

```
+-----------------------------------------------------------------------------------------------------------------------+
|                               FIGURE: MULTI-TASK MATCHORDINALNET ARCHITECTURE                                         |
|                                                                                                                       |
|  Input x in R^61           Shared Regularized Bottleneck               Dual Output Heads               Loss Functions |
|                                                                                                                       |
|  (x_1) ───────┐            ┌────────────────────────────┐                                                             |
|  (x_2) ───────┼──────────▶ │ (h_1) ──────────▶ (h_1)    │ ──────────▶ (z_H, z_D, z_A)     ──▶ Softmax + Smooth CE     |
|  (x_3) ───────┼──────────▶ │ (h_2) ──────────▶ (h_2)    │             [Head 1: 1X2]           (L_1X2)            │ |
|   :           │            │  :                 :       │                                                        │ |
|  (x_61) ──────┘            │ (h_64) ─────────▶ (h_32)   │ ──────────▶ (-3, -2, -1, 0..+3) ──▶ Softmax + Margin CE  │ |
|                            │ [LayerNorm+GELU] [LN+GELU] │             [Head 2: Margin]        (0.35 * L_margin)  │ |
|                            └────────────────────────────┘                                                        │ |
|                                                                                                                  ▼    |
|                                                                                      Joint: L_total = L_1X2 + 0.35*L_m|
+-----------------------------------------------------------------------------------------------------------------------+
```

---

## SLIDE 6: Preliminary Proof-of-Concept & Benchmark Validation
### Title: Proof-of-Concept: Empirical Validation & Technical Deliverables
**Subtitle: Baseline Benchmark Performance Against Commercial Odds**

#### Presentation Points:
* **Validation Methodology:**
  * Evaluated across 2,320 completed Premier League matches (2020/21 through 2025/26), enforcing expanding chronological walk-forward splits to prevent lookahead leakage.
  * Models evaluated against naive baselines (uniform, class frequency), simple public methods (logistic regression on Elo difference, time-decayed Poisson team strength) and bookmaker odds (Bet365 and market average, pre-closing and closing; Pinnacle closing where available). Full table: `docs/benchmark_2025_2026.md`.
* **Calibration & Decision Policy Highlights:**
  * **Temperature Scaling ($T^* = 0.973$):** fitted only on out-of-fold predictions from seasons before the holdout (1,520 matches); holdout Expected Calibration Error **0.036**.
  * **Honest finding:** after removing a squad-selection leak and refreshing 2025/26 player data, the ensemble trails every bookmaker benchmark and is statistically indistinguishable from a one-feature Elo model. The model never predicts a draw by argmax.
* **Core Technical Deliverables Completed:**
  * Fully normalized relational schema and automated ETL ingestion pipeline that reports failures instead of skipping them.
  * 61-feature extraction engine; Expected XI built only from information available before kick-off.
  * Multi-model ensemble (CatBoost, XGBoost, LightGBM, MatchOrdinalNet) with post-hoc calibration.
  * FastAPI scoring endpoint.

#### Comparative Benchmark Results Table (2025/26 holdout, 380 matches; lower is better):
| Model / benchmark | Log Loss | RPS | Accuracy (argmax) |
| :--- | :---: | :---: | :---: |
| Uniform (1/3 each) | 1.0986 | 0.2322 | 42.63% |
| Logistic regression on Elo difference | 1.0322 | 0.2106 | 47.37% |
| **Calibrated production ensemble** | **1.0413** | **0.2121** | **49.21%** |
| Bet365 pre-closing odds (Fri/Tue) | 1.0185 | 0.2057 | 48.95% |
| Market average closing odds | 1.0118 | 0.2045 | 49.47% |

Ensemble minus Bet365 pre-closing: +0.0228 log loss (95% paired-bootstrap interval +0.0032 to +0.0407), i.e. significantly worse. Ensemble minus Elo logistic regression: +0.0092 (interval -0.0069 to +0.0246), i.e. no detectable difference.
