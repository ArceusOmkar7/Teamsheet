# docs/nn_diagrams.md
# Neural Network Architecture Diagrams

Mermaid flowchart diagrams for every major component of the football prediction
deep learning system. These complement the architecture guide in
`docs/deep_learning_architecture_guide.md`.

---

## 1. MatchMLP — Multi-Task Architecture (T-24h Pre-Lineup)

Input: 52 standardised features (34 team-only + 18 Expected XI aggregations).
The shared backbone compresses the input into a 32-dimensional latent vector,
which is then decoded by two independent task heads.

```mermaid
flowchart TD
    IN["Input Features\n52 columns\nStandardScaler μ=0, σ=1"]

    IN --> L1
    subgraph Backbone ["Shared Backbone — Bottleneck MLP"]
        L1["Linear(52 → 128)\nBatchNorm1d(128)\nGELU\nDropout(p=0.2)"]
        L2["Linear(128 → 64)\nBatchNorm1d(64)\nGELU\nDropout(p=0.2)"]
        L3["Linear(64 → 32)\nBatchNorm1d(32)\nGELU\nDropout(p=0.2)"]
        L1 --> L2 --> L3
    end

    L3 --> H1
    L3 --> H2

    subgraph Head1 ["Head 1 — Match Outcome"]
        H1["Linear(32 → 3)\nRaw Logits"]
        H1 --> TS["Temperature Scaler\nT learned on val set\n÷ T → Softmax"]
        TS --> OUT1["P(Home) | P(Draw) | P(Away)\nFair Decimal Odds"]
    end

    subgraph Head2 ["Head 2 — Goal Difference"]
        H2["Linear(32 → 1)\nNo Activation"]
        H2 --> OUT2["Expected Goal\nMargin (ŷ ∈ ℝ)\nHuber Loss"]
    end
```

---

## 2. PlayerMLP — Multi-Task Architecture (Per Player-Match)

Input: 52+ standardised features (37 numerical + one-hot encoded role/position/foot).
Three regression/binary heads share one backbone.

```mermaid
flowchart TD
    INP["Input Features\n52+ columns\nStandardScaler μ=0, σ=1"]

    INP --> PL1
    subgraph PBackbone ["Shared Backbone — Bottleneck MLP"]
        PL1["Linear(52 → 128)\nBatchNorm1d(128)\nGELU\nDropout(p=0.2)"]
        PL2["Linear(128 → 64)\nBatchNorm1d(64)\nGELU\nDropout(p=0.2)"]
        PL3["Linear(64 → 32)\nBatchNorm1d(32)\nGELU\nDropout(p=0.2)"]
        PL1 --> PL2 --> PL3
    end

    PL3 --> PH1
    PL3 --> PH2
    PL3 --> PH3

    subgraph PHead1 ["Head 1 — Performance Score"]
        PH1["Linear(32 → 1)\nHuber Loss\nRegression"]
        PH1 --> POUT1["Fantasy Score ŷ\n(composite metric ~0–15)"]
    end

    subgraph PHead2 ["Head 2 — Expected Minutes"]
        PH2["Linear(32 → 1)\nHuber Loss\nRegression"]
        PH2 --> POUT2["Minutes Played ŷ\nclipped 0–90"]
    end

    subgraph PHead3 ["Head 3 — Goal Involvement"]
        PH3["Linear(32 → 1)\nBCEWithLogits\nBinary"]
        PH3 --> SIG["Sigmoid at inference\n→ P(goal or assist)"]
    end
```

---

## 3. Walk-Forward Expanding Window Validation

Chronological, no data leakage. Each fold's training set expands by one season.
The 2024/25 season is held out entirely for final evaluation.

```mermaid
gantt
    title Walk-Forward Validation Timeline (EPL Seasons)
    dateFormat YYYY
    axisFormat %Y

    section Fold 1
    Train 2020/21     :done, f1t, 2020, 1y
    Val   2021/22     :active, f1v, 2021, 1y

    section Fold 2
    Train 2020-2022   :done, f2t, 2020, 2y
    Val   2022/23     :active, f2v, 2022, 1y

    section Fold 3
    Train 2020-2023   :done, f3t, 2020, 3y
    Val   2023/24     :active, f3v, 2023, 1y

    section Final Holdout
    All-Dev 2020-2024 :done, fd, 2020, 4y
    Test  2024/25     :crit, ftest, 2024, 1y
```

---

## 4. Multi-Task Loss Combination

How the two MatchMLP loss terms combine into a single backpropagation signal.

```mermaid
flowchart LR
    P["Predicted Probs\nP(H), P(D), P(A)"]
    GD["Predicted Goal\nDiff ŷ"]
    YR["True Result\n0=H, 1=D, 2=A"]
    YG["True Goal\nDiff y"]

    P -->|CE Loss| LCE["L_CE = −Σ y_k · log(p̂_k)"]
    GD -->|Huber Loss| LH["L_Huber(δ=1.0)\n½(y−ŷ)² if |e|≤1\nδ(|e|−½δ) otherwise"]
    YR --> LCE
    YG --> LH

    LCE --> TOTAL["L_total = L_CE + 0.25 × L_Huber"]
    LH --> TOTAL

    TOTAL --> BACK["Backpropagation\nAdamW + CosineAnnealingLR\nGrad Clip ‖g‖₂ ≤ 1.0"]
```

---

## 5. Temperature Scaling Calibration Pipeline

Post-hoc calibration applied after training. Does not change model weights
or accuracy — only adjusts the confidence level of probabilities.

```mermaid
flowchart TD
    TRN["Training Set\n(Seasons 2020–2023)"]
    VAL["Validation Set\n(Season 2023/24)"]
    TST["Test Set\n(Season 2024/25)"]

    TRN -->|Train MatchMLP weights| MODEL["Trained MatchMLP\n(frozen weights)"]
    MODEL -->|Forward pass| VLOGS["Val Logits z_i\n(raw, overconfident)"]
    VAL --> VLOGS

    VLOGS -->|L-BFGS optimise T\non val NLL| TSCALER["TemperatureScaler\nT* = argmin_T NLL(z/T, y_val)\n(single scalar parameter)"]

    TST -->|Forward pass| TLOGS["Test Logits z_j"]
    MODEL --> TLOGS

    TLOGS -->|Divide by T*| SCALED["Scaled Logits z_j / T*"]
    SCALED -->|Softmax| CALPROBS["Calibrated Probabilities\nP̂(H) | P̂(D) | P̂(A)\nECE ↓, NLL ↓"]
```

---

## 6. End-to-End Inference Pipeline (FixturePredictor)

```mermaid
flowchart TD
    CLI["CLI Input\n--home Arsenal\n--away Chelsea\n--horizon pre_lineup"]

    CLI --> RESOLVE["Entity Resolver\nresolve_team_id()\nARS, CHE"]
    RESOLVE --> LOOKUP["Feature Lookup\nmatch_features.csv\nLatest rolling context\nper team"]
    LOOKUP --> FEATROW["Synthetic Feature Row\n52 values: Elo, form pts,\nxG, expected XI scores,\nweather defaults"]

    FEATROW --> SCALER["StandardScaler.transform()\nLoaded from scaler_match_pre.joblib"]
    SCALER --> MATCHMLP["MatchMLP (eval mode)\nLoaded from match_mlp_pre_lineup.pt"]
    MATCHMLP --> LOGITS["Raw Logits + ĜD"]
    LOGITS --> CALIBRATOR["TemperatureScaler\ncalibrator_match_pre.pt\nT*≈1.15"]
    CALIBRATOR --> MATCHPROBS["Match Probabilities\nP(H)=48.3% P(D)=24.1% P(A)=27.6%\nFair odds: 2.07 / 4.15 / 3.62\nExpected GD: +0.34"]

    FEATROW --> PLAYERSCALER["Player feature rows\nfor ARS + CHE squads\nfrom player_features.csv"]
    PLAYERSCALER --> PSCALER["StandardScaler.transform()\nscaler_player.joblib"]
    PSCALER --> PLAYERMLP["PlayerMLP (eval mode)\nplayer_mlp.pt"]
    PLAYERMLP --> PLAYEROUT["Top 5 players per team\nScore | Minutes | GI%"]

    MATCHPROBS --> CARD["Prediction Card\nformat_card() or --json"]
    PLAYEROUT --> CARD
```
