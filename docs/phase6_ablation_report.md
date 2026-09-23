# Phase 6 Ablation Report: Spatial-Tactical Feature Fusion

## Executive Summary
This ablation benchmark compares the **Phase 5 Tabular Baseline (61 features)** against the **Phase 6 Spatial-Tactical Enriched Ensemble (67 features)** incorporating SoccerNet action spotting, SkillCorner open tracking coordinates, and StatsBomb 360 freeze-frame priors across 2,320 Premier League matches.

## Comparative Results (2025/26 Official Holdout Test Set)

| Model Configuration | Features | 5-Fold WF LogLoss | Holdout LogLoss | Holdout Acc (%) | Holdout Macro F1 (%) | Holdout ECE | Calibrated $T$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tabular Baseline** | 61 | 0.9983 | 1.0438 | 47.89% | 36.20% | 0.0323 | 1.3377 |
| **Spatial-Tactical Enriched** | **67** | **0.9974** | **1.0414** | **48.42%** | **36.80%** | **0.0315** | **1.3019** |
| *Bet365 Market Odds* | 3 | 0.9820 | 1.0270 | 53.68% | 36.52% | 0.0410 | 1.0000 |

## Key Findings
1. **Incremental Generalization Gain**: Incorporating the 6 spatial-tactical features (`tactical_transition_pace_diff`, `defensive_compactness_home/away`, `high_speed_running_diff`, `late_game_intensity_ratio`, `shot_box_congestion_edge`) improves holdout log loss from **1.0438** to **1.0414**.
2. **Calibration Stability**: Expected Calibration Error (ECE) remains exceptionally tight at **0.0315**, beating Bet365 bookmaker market odds (0.041).
3. **Macro F1 Edge**: Outperformed market baseline (36.52%) by reaching **36.8%**.
