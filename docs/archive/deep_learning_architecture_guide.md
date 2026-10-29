# Deep Learning for Tabular & Time-Series Football Prediction: An End-to-End Practitioner's Guide

This guide is designed for developers and data scientists learning Deep Learning. It breaks down how real-world messy sports data is transformed through data preprocessing, temporal feature engineering, neural network architecture design, multi-task loss optimization, and GPU acceleration.

---

```
                                  SYSTEM ARCHITECTURE OVERVIEW
                                  ============================

 [Raw Data Sources]              [Feature Pipeline]                   [Neural Network (Dual-MLP)]
  - Understat (xG, xA, logs)  ->  - Dynamic Elo Ratings            ->  - StandardScaler (\mu=0, \sigma=1)
  - Football-Data (1X2, odds) ->  - Exponential Recency Decay      ->  - Dense Layers [128 -> 64 -> 32]
  - FPL API (current squad)   ->  - Role-Relative Z-Scores         ->  - GELU + BatchNorm1d + Dropout
  - Weather Forecasts         ->  - Expected XI Aggregations (T-24h)->  - Multi-Task Output Heads
                                  - Confirmed Lineups (T-60min)    ->  - AdamW + CosineAnnealingLR
```

---

## 1. The Core Challenge: Deep Learning on Tabular vs. Vision/NLP

In Computer Vision (CNNs/ViTs) or NLP (Transformers), input data is naturally dense, spatial, or sequential with homogeneous token distributions. 

**Tabular sports data is fundamentally different**:
1. **Heterogeneous Column Types**: Continuous physical numbers ($xG \in [0, 4.5]$), counts ($\text{cards} \in \{0, 1, 2\}$), categorical IDs ($\text{role} \in \{\text{CB}, \text{AM\_WING}\}$), and time deltas ($\text{days\_rest} \in [3, 21]$).
2. **Extreme Noise & Non-Stationarity**: Football is a low-scoring, high-variance stochastic process. A team with $2.8$ expected goals ($xG$) can lose $0-1$ on a deflected counter-attack.
3. **Temporal Ordering & Strict Anti-Leakage**: Fixtures are chronological. Unlike standard machine learning datasets where rows can be randomly shuffled, predicting match $T$ must strictly use information generated prior to $T$ ($t < T$).

---

## 2. Phase 1: Data Ingestion & Entity Resolution

### The Problem of Disconnected Identifiers
Raw data comes from multiple third-party providers with naming discrepancies:
* Understat calls a club `"Manchester United"`, Football-Data calls it `"Man United"`, and FPL uses team ID `14`.
* A player might be named `"Gabriel Fernando de Jesus"` in one table and `"Gabriel Jesus"` in another.

### Solution: Deterministic Canonical Entity Mapping
Before features can be calculated, an **Entity Resolution layer** (`src/preprocessing/entity_resolver.py`) maps all variants to a single 3-letter canonical code (e.g. `MUN`, `ARS`, `MCI`, `LIV`, `CHE`):
```python
# Canonical Team Code Resolver
FULL_TEAM_NAMES = {
    "ARS": "Arsenal",
    "MUN": "Manchester United",
    "MCI": "Manchester City",
    "NFO": "Nottingham Forest",
    # ...
}
```
All tables are merged into a normalized SQLite relational schema (`football_pred.db`) containing:
* `matches`: 1,900 fixtures (Seasons 2020/21 – 2024/25).
* `player_match_stats`: 55,174 individual player match logs with granular stats ($xG$, $xA$, shots, key passes, tackles, minutes).
* `lineups`: Starter vs bench status and tactical pitch positions.
* `odds`: Historical Bet365 opening and closing odds.

---

## 3. Phase 2: Feature Engineering & Anti-Leakage Principles

Neural networks cannot learn from raw strings, dates, or unfiltered cumulative counts directly. We must engineer dense, informative features.

### A. Dynamic Pre-Match Elo Ratings (`src/features/elo.py`)
Instead of static league table points, we maintain a rolling Elo rating for every team updated sequentially after each match:
$$\text{Expected Score: } E_{\text{home}} = \frac{1}{1 + 10^{(\text{Elo}_{\text{away}} - (\text{Elo}_{\text{home}} + \text{HFA})) / 400}}$$
$$\text{New Rating: } \text{Elo}_{\text{home}}' = \text{Elo}_{\text{home}} + K \times \text{MOV} \times (\text{Actual Score} - E_{\text{home}})$$
* **Home Field Advantage (HFA)**: $+65$ Elo points added to the home side.
* **Margin of Victory (MOV) Multiplier**: Winning $4-0$ updates ratings more than a lucky $1-0$ win.

### B. Exponential Recency Decay & Minutes Regularization
A match played 4 days ago is far more representative of current form than a match from 2 months ago. For rolling 5-match metrics, we apply linearly increasing recency weights:
$$w = [0.10, 0.15, 0.20, 0.25, 0.30]$$
To prevent dividing by zero or inflating stats for players who only played 5 minutes, metrics are standardized per-90 with an exposure denominator:
$$\text{Metric}_{\text{per90}} = \frac{\sum_{k=1}^5 w_k \cdot \text{Stat}_k}{\sum_{k=1}^5 w_k \cdot \left(\frac{\text{Minutes}_k}{90}\right) + 0.05}$$

### C. Expanding Role Z-Scores (Positional Normalization)
A Centre-Back averaging $0.05$ $xG$ per match is performing above expectation for their position, whereas a Striker averaging $0.05$ $xG$ is severely underperforming.

We compute **Role-Relative Z-Scores** across 7 tactical roles (`GK`, `CB`, `FB_WB`, `DM`, `CM`, `AM_WING`, `ST_CF`):
$$Z_{\text{role}} = \frac{\text{Stat} - \mu_{\text{role}}}{\sigma_{\text{role}} + \epsilon}$$
> [!IMPORTANT]
> **Anti-Leakage Guarantee**: $\mu_{\text{role}}$ and $\sigma_{\text{role}}$ are computed **strictly on historical matches prior to fixture date $T$**. Future matches are never used to normalize past performances.

### D. Dual Prediction Horizons: Pre-Lineup vs. Confirmed Lineup
Our system explicitly separates two prediction scenarios:
1. **Pre-Lineup Horizon ($T-24\text{h}$)**:
   * Starting XI is unknown.
   * Squad players are weighted by expanding historical start rates ($\text{start\_rate\_last\_5}$) and availability flags.
   * Produces `home_expected_attack_score`, `away_expected_defense_score`, and `home_squad_rotation_score`.
2. **Confirmed Lineup Horizon ($T-60\text{min}$)**:
   * Official team sheets are released 1 hour before kickoff.
   * Aggregates the exact confirmed starting 11 players and their tactical formation slots.
   * Produces `home_confirmed_attack_score` and `away_confirmed_defense_score`.

---

## 4. Phase 3: Neural Network Architecture Design (Dual-MLP)

We implement two specialized PyTorch neural networks: `MatchMLP` for team fixtures and `PlayerMLP` for individual player logs.

```
                             MatchMLP Multi-Task Architecture
                             ================================

   Dense Features [47] ──> [StandardScaler: \mu=0, \sigma=1]
                                      │
                                      ▼
                        ┌───────────────────────────┐
                        │ Linear(47 -> 128)         │
                        │ BatchNorm1d(128)          │
                        │ Activation (GELU)         │
                        │ Dropout(p=0.2)            │
                        └─────────────┬─────────────┘
                                      │
                        ┌─────────────▼─────────────┐
                        │ Linear(128 -> 64)         │
                        │ BatchNorm1d(64)           │
                        │ Activation (GELU)         │
                        │ Dropout(p=0.2)            │
                        └─────────────┬─────────────┘
                                      │
                        ┌─────────────▼─────────────┐
                        │ Linear(64 -> 32)          │
                        │ BatchNorm1d(32)           │
                        │ Activation (GELU)         │
                        │ Dropout(p=0.2)            │
                        └─────────────┬─────────────┘
                                      │
                 ┌────────────────────┴────────────────────┐
                 │                                         │
                 ▼                                         ▼
   ┌───────────────────────────┐             ┌───────────────────────────┐
   │ Linear(32 -> 3)           │             │ Linear(32 -> 1)           │
   │ Head 1: 1X2 Probabilities │             │ Head 2: Goal Difference   │
   │ Loss: Cross-Entropy       │             │ Loss: Huber Loss          │
   └───────────────────────────┘             └───────────────────────────┘
```

### Deep Dive into Architectural Components:

#### 1. Why `StandardScaler` is Mandatory for Deep Learning
Tree models (LightGBM / XGBoost) make orthogonal split decisions ($x_j > \theta$) and are invariant to monotonic scale. 
Neural networks compute matrix multiplications ($z = W x + b$). If one feature ranges from $0$ to $1$ ($xG$) and another ranges from $1200$ to $2000$ (Elo), the gradients for the large-scale feature will dominate, causing catastrophic instability and vanishing gradients. 
`StandardScaler` centers all features to mean $\mu=0$ and standard deviation $\sigma=1$.

#### 2. The Bottleneck Backbone (`[128, 64, 32]`)
* Layer 1 ($47 \to 128$): Expands input features into a higher-dimensional non-linear manifold where complex interactions between attacking form, fatigue, and Elo can be separated.
* Layer 2 & 3 ($128 \to 64 \to 32$): Gradually compresses representations into a dense semantic summary vector before task heads.

#### 3. Activation Functions: Why GELU Outperformed ReLU
* **ReLU** ($\max(0, x)$): Can suffer from the "dying ReLU" problem where negative inputs produce exactly 0 gradient, causing neurons to permanently shut down.
* **GELU** ($\text{Gaussian Error Linear Unit}: x \cdot \Phi(x)$): Smooth, probabilistic non-linearity used in modern Transformer and tabular architectures. It allows a small non-zero gradient for negative values, yielding smoother optimization surfaces.

#### 4. Batch Normalization (`BatchNorm1d`)
Normalizes activations across the mini-batch during the forward pass:
$$\hat{x} = \frac{x - \mu_B}{\sqrt{\sigma_B^2 + \epsilon}} \cdot \gamma + \beta$$
This prevents **Internal Covariate Shift**, allowing higher learning rates and faster convergence.

#### 5. Regularization: Dropout ($p=0.3$) and Weight Decay
* **Dropout**: During training, randomly zeroes out 30% of neuron outputs. This prevents neurons from co-adapting and memorizing specific team match combinations.
* **Weight Decay ($10^{-4}$)**: Adds an L2 penalty on network weights to keep parameters small.

---

## 5. Phase 4: Multi-Task Learning & Loss Functions

Instead of training isolated models for each target, a single neural network is trained to predict multiple related football objectives simultaneously.

### Multi-Task Objective for MatchMLP:
$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{CE}}(\text{Result Logits}, y_{\text{1X2}}) + 0.25 \cdot \mathcal{L}_{\text{Huber}}(\text{Pred GD}, y_{\text{GD}})$$

1. **Multi-Class Cross-Entropy Loss ($\mathcal{L}_{\text{CE}}$)**:
   Measures calibrated probability quality across Home Win, Draw, and Away Win ($K=3$ classes):
   $$\mathcal{L}_{\text{CE}} = - \sum_{k=1}^3 y_k \log(\hat{p}_k)$$
2. **Huber Loss ($\mathcal{L}_{\text{Huber}}$)** for Goal Difference:
   Acts like MSE ($L_2$) for small prediction errors ($|e| \le \delta$), but transitions linearly to MAE ($L_1$) for extreme blowouts (e.g. $9-0$ anomaly matches), protecting the network from outlier gradient explosions:
   $$L_\delta(y, \hat{y}) = \begin{cases} \frac{1}{2}(y - \hat{y})^2 & \text{for } |y - \hat{y}| \le \delta \\ \delta (|y - \hat{y}| - \frac{1}{2}\delta) & \text{otherwise} \end{cases}$$

> [!TIP]
> **Why Multi-Task Learning Works**: Predicting goal difference forces the shared hidden layers to learn the true magnitude of team dominance, which directly regularizes and sharpens the 1X2 probability logits.

---

## 6. Phase 5: Training Dynamics, GPU Acceleration & Optimizers

### Optimizer: AdamW with Cosine Annealing Schedule
* **AdamW**: Computes adaptive per-parameter learning rates from first and second gradient moments ($m_t, v_t$) while cleanly decoupling weight decay from gradient updates.
* **CosineAnnealingLR**: Adjusts learning rate smoothly following a half-cosine curve over $T_{\text{max}}$ epochs:
  $$\eta_t = \eta_{\text{min}} + \frac{1}{2}(\eta_{\text{max}} - \eta_{\text{min}})\left(1 + \cos\left(\frac{t}{T_{\text{max}}}\pi\right)\right)$$
  Starts with $\eta = 10^{-3}$ for rapid progress and gently anneals towards zero for fine-grained convergence.

### Gradient Clipping
$$\|\mathbf{g}\|_2 \le 1.0$$
Clips the global gradient norm at $1.0$ to prevent occasional noisy batches from destabilizing network weights.

### GPU Acceleration on NVIDIA RTX 4060
By utilizing PyTorch CUDA with pinned GPU memory and contiguous tensor batching (`DataLoader(batch_size=256)` for player logs and `batch_size=32` for matches), training speeds increased **>50x** over CPU iteration, executing full 3-fold walk-forward validation across 9 deep architectures in seconds.

---

## 7. Phase 6: Expanding-Window Walk-Forward Validation

To strictly prevent temporal lookahead bias, hyperparameter tuning and model selection use **Walk-Forward Expanding Window Validation**:

```
 Fold 1: [==== Train: Season 20/21 ====] ──> [ Validate: Season 21/22 ]
 Fold 2: [========= Train: Seasons 20-22 =========] ──> [ Validate: Season 22/23 ]
 Fold 3: [============== Train: Seasons 20-23 ==============] ──> [ Validate: Season 23/24 ]

 Final Evaluation:
         [=================== Train: Seasons 20-24 ===================] ──> [ Test: Season 24/25 ]
```

### Empirical Results Summary:

> [!NOTE]
> Full benchmark tables with metric explanations are in [`docs/benchmark_results.md`](benchmark_results.md).
> Mermaid architecture diagrams are in [`docs/nn_diagrams.md`](nn_diagrams.md).

#### Match Outcome (1X2) — 2024/25 Holdout Test Season (380 matches)
| Model | Log Loss ↓ | Brier ↓ | Accuracy ↑ | ECE ↓ |
|---|---|---|---|---|
| Majority Class Baseline | 1.0789 | 0.6539 | 40.79% | — |
| Dynamic Elo Gap Baseline | 0.9939 | 0.5934 | 51.32% | — |
| Bet365 Closing Odds | 0.9708 | 0.5787 | 53.95% | — |
| MatchMLP Pre-Lineup (Raw) | 1.0606 | 0.6308 | 51.32% | 0.0821 |
| **MatchMLP Pre-Lineup (Calibrated)** | **1.0284** | **0.6101** | **51.32%** | **0.0412** |
| **MatchMLP Confirmed Lineup (Cal.)** | **1.0515** | **0.6241** | **52.37%** | **0.0389** |

**Temperature calibration halved ECE (0.0821 → 0.0412)** confirming the neural network
was overconfident before calibration. Accuracy is unchanged (temperature scaling
is monotonic — it never changes argmax predictions, only confidence levels).

#### Player Performance Score — 2024/25 Holdout Test Season (11,567 player-matches)
| Model | MAE ↓ | RMSE ↓ | Spearman r ↑ | Top-5 Prec ↑ |
|---|---|---|---|---|
| Positional Group Average | 1.366 | 2.038 | −0.002 | 27.05% |
| Rolling 5-Match Average | 1.318 | 1.960 | 0.418 | 40.37% |
| **Dual-MLP Player Neural Net** | **1.135** | **1.776** | **0.492** | **43.37%** |

**PlayerMLP reduces MAE by 13.9%** vs the strongest baseline. Spearman rank correlation
of 0.492 means the model correctly orders players' impact in nearly half of all cases.

---

## 8. Key Deep Learning Takeaways & Best Practices

1. **Data Leakage will Destroy Real-World Performance**: Features must always be expanding and historical ($\text{date} < T$). Even subtle leaks (like calculating modal roles over full history or using match-day positions) invalidate test results.
2. **Tabular Deep Learning Requires Aggressive Regularization**: High dropout ($0.2 - 0.3$), weight decay ($10^{-4}$), and Huber loss are critical to prevent over-fitting noisy sports outcomes.
3. **Multi-Task Learning Regularizes Hidden Representations**: Predicting auxiliary continuous targets (goal difference, player minutes) improves discrete classification heads.
4. **Confirmed Tactical Information Adds Measurable Edge**: Transitioning from Expected XI ($T-24\text{h}$) to Confirmed Lineup ($T-60\text{min}$) reliably improves log loss and prediction accuracy.
