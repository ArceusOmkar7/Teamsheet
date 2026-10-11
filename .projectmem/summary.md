# projectmem - football_pred

_Last updated: 2026-10-11_

## Project purpose
End-to-end machine learning and deep learning system predicting English Premier League team match outcomes (1X2 probabilities, goal difference) and player performance (minutes, fantasy score, goal involvement) by fusing team context, player availability, and Expected XI lineup aggregations.

## Recent issues
- [OPEN] #0008 Phase 6 'SoccerNet/SkillCorner/StatsBomb' features are not sourced from that data: fetchers hold hand-typed CANONICAL_*_PRIORS dicts and the 6 spatial-tactical features are formulas over rolling shots/goals/rest days (mislabelled e.g. high_speed_running, compactness m2); ablation claim of real signal unsupported (+0.0024 LL on 380 matches) [src/features/spatial_tactical_features.py] (open)
- [DONE] #0007 Bet365 benchmark labelled 'closing' but built from B365H/D/A (pre-closing, collected Fri/Tue per football-data notes); closing B365C*, Pinnacle PSC*, AvgC* columns are in raw data but unused; docs disagree (phase6 report 1.0270/53.68% vs computed 1.0185/48.95%; plan.md 0.9416/56.58% stale) [src/preprocessing/build_schema.py:170] -> Benchmark labels corrected (B365H/D/A = pre-closing, Fri/Tue) across API/UI/docs; temperature now fit on folds 1-4 OOF only (T=0.9731); new src/models/benchmark.py scores vs Bet365 pre-closing/closing, market average pre-closing/closing, Pinnacle closing (210/380 coverage), uniform, class freq, LR(elo_diff), time-decayed Poisson, with log loss/RPS/Brier and paired bootstrap CIs; report docs/benchmark_2025_2026.md (commits 08f1542, 71be910, 1e51f45, 0d57859, 53e52f9) [src/models/benchmark.py] (fixed)
- [DONE] #0006 Expected-XI features use a post-hoc candidate pool: pool = players with >=1 minute in that match (14.5/team, exactly 11 starters), so who was injured/rotated out leaks into training features; unavailable at T-24h inference [src/features/match_features.py:82] -> Expected-XI pool now built from appearances strictly before the match date (build_prematch_pool, 200-day window, previous-appearance features); tests in tests/test_expected_xi.py pass. Honest holdout effect: LGBM 1.0458->1.0520, LR(61) 1.0524->1.0756 (old numbers had same-match squad leakage); starter_availability_diff signal fell 0.061->0.019 (commit 6003fc9, data 9873ce3) [src/features/expected_xi.py] (fixed)
- [OPEN] #0005 player_match_stats/player_features end 2025-05-25: 21 of 67 match features (all Expected XI, fatigue, bench, star-absence) are constant defaults in 2025/26 holdout and 2026/27; holdout and live predictions run with player pipeline dead; no test guards constant features [src/features/match_features.py:175] (open)
- [DONE] #0004 Squad/XI display shows long-departed players: players.csv ids (FPL_n) never match player_features ids (UND_n), so current-squad join is empty and fallback uses each player's last-ever team; no expiry, no GK/position constraints (NCA shows 4 GKs, CHE shows Rudiger/Lukaku/Alonso last seen 2022) [src/models/predict_fixture.py:424] -> Predictor squads come from FPL-snapshot open spells via the FPL-Understat crosswalk (no last-club fallback) and the XI is position-constrained (1 GK, >=3 defenders) via src/features/expected_xi.py; regression test test_predicted_squads_only_contain_current_club_players + test_xi_has_one_keeper_and_minimum_defenders pass (commits fe3750d, 6003fc9) [src/models/predict_fixture.py] (fixed)
  - Partial attempt: Crosswalk (Reep opta->understat + exact-name fallback) + squad_membership open spells from FPL snapshot; predictor pool = current FPL squad only. CHE/NCA/SUN/COV now show only current-squad players (regression test passes). Still open: no position constraint (multiple GKs possible) -> A4 [src/models/predict_fixture.py]
- [DONE] #0003 Frontend reads as generic AI dashboard and shows fabricated/stale values: deriveFormGuide invents W/D/L from points, hardcoded benchmark summary (0.9861 log loss is the old 2024/25 holdout), hardcoded footer/explorer counts, invented freeze-frame dynamic xG formula, radar ||50 fallback, scatter clamped fake scaling -> Teamsheet redesign shipped (finish review: ship after two fix rounds). Claim-and-Proof world across Predictor, Fixtures, Data explorer, Benchmarks; all on-screen figures come from the API; backend placeholders (matchweek 28, attack/defence defaults, venue) hidden in the UI and noted for backend follow-up. npm run build and design detector clean. (fixed)
- [DONE] #0002 Engineered modern broadcast matchroom redesign and Vercel performance optimization for frontend with zero fabricated figures -> Implemented modern Broadcast Matchroom Terminal redesign and Vercel React performance optimization suite across all 9 frontend files with clean npm run build and npm run lint verification. Zero fabricated figures. (fixed)
- [DONE] #0001 STALE API BUG: train_match_models.py and train_player_models.py used old 3-tuple load_match_splits unpack — API returns 6 values (X_train, X_val, X_test, targets, features, X_all_dev). Both were silently broken at runtime. [src/models/train_match_models.py] -> FIXED issue #0001: Updated both train_match_models.py and train_player_models.py to unpack all 6 return values from load_match_splits/load_player_splits. Also updated feature_set arg from 'combined' to 'pre_lineup' to match current split modes. [src/models/train_match_models.py] (fixed)

## Decisions
- Dual-level prediction hierarchy combining team-level match outcome probabilities (1X2, goal difference) with individual player-level performance and availability predictions [src/models/]
- Strict chronological time-based splits (Train 2020-2023 [1140 matches], Val 2023/24 [380 matches], Holdout Test 2024/25 [380 matches]) and walk-forward validation with zero temporal leakage [src/models/splits.py]
- Dual-mode feature inference supporting pre-lineup T-24h (Expected XI probability-weighted aggregations) and post-lineup T-60min (Confirmed starting XI aggregations) feature sets [src/features/match_features.py]
- Deterministic canonical entity resolution mapping disparate naming conventions across Football-Data, Understat, and FPL into 3-letter team codes and unified player IDs [src/preprocessing/entity_resolver.py]
- Custom 7-role positional taxonomy (GK, CB, FB_WB, DM, CM, AM_WING, ST_CF) with role-relative expanding z-scores for context-aware player evaluation [src/features/player_features.py]
- Multi-task PyTorch neural architectures (MatchMLP and PlayerMLP) sharing feature representations to simultaneously predict discrete classification and continuous regression targets [src/models/neural_net.py]
- Implement probability calibration module (calibration.py) supporting Temperature Scaling, Isotonic Regression, and Expected Calibration Error (ECE) for multi-class match predictions
- Trained, temperature-calibrated, and persisted production PyTorch neural networks (MatchMLP pre/confirmed and PlayerMLP) to models/ with ECE reduction from 0.2136 to 0.1141
- All source files must have a module-level docstring: one-liner, inputs/outputs, key design decisions, CLI run command. Standard format established across 16 files in src/models/, src/features/, src/preprocessing/. [src/]
- Benchmark doc (docs/benchmark_results.md) and NN diagram doc (docs/nn_diagrams.md) are now the canonical references for Phase 4 evaluation numbers and architecture. deep_learning_architecture_guide.md is the narrative; benchmark_results.md has the tables. [docs/]
- Enhanced evaluate_match_classification to report per-class F1 (Home/Draw/Away) and Draw Recall/Precision to monitor draw underprediction during Phase 5A tuning.
- Adopt post-processing decision threshold scaling (alpha=1.70 for draws) instead of training loss weighting. It achieves 30.5% draw recall (vs 3.7%) and boosts Macro F1 to 47.55% without corrupting probability calibration.
- Retain multi-task auxiliary head for MatchMLP with w_gd=0.25: empirical walk-forward sweep proves joint training with Goal Difference reduces LogLoss (1.1904 -> 1.1710) and increases Macro F1 (42.25% -> 43.87%) compared to single-task outcome classification.
- Regularization mandate for Phase 5B: with expansion into tactical, squad depth, and interaction terms, enforce L1/L2 penalties (reg_alpha, reg_lambda in GBDT; weight_decay in NN), shallow tree depths (max_depth<=3), feature correlation pruning (drop r > 0.85), and dropout (0.2-0.3) to prevent overfitting on 1,140 train matches.
- Retain 9 leak-free Phase 5B features (corners diff, bench quality diff, SOT ratio diff, starter fatigue 14d, fouls diff, set-piece edge, attack dominance ratio, star absence diff, elo x rest) and prune home_venue_fortress (r=0.916 collinearity).
- Enforce GBDT Regularization Mandate (L1 reg_alpha=1.0, L2 reg_lambda=2.0, max_depth=3, colsample=0.70, min_child_samples=25) and NN Dropout 0.25 + Weight Decay 1e-4. Breaks the sub-1.000 Walk-Forward LogLoss barrier (LightGBM: 0.9973, XGBoost: 0.9893).
- Adopt CatBoost and Optuna-tuned XGBoost/LightGBM: CatBoost achieved new state-of-the-art Walk-Forward LogLoss of 0.9841 due to symmetric oblivious tree regularization. Optuna confirmed optimal trees require shallow depth (max_depth=2) and heavy L1/L2 penalties (reg_alpha=3.9, reg_lambda=5.4).
- Adopt Discrete 7-Class Goal Margin classification head for neural network over continuous Huber loss: forces multi-modal margin probability learning and improves Neural Network LogLoss from 1.1492 to 1.1246.
- Optimal simplex-weighted ensemble (CatBoost 77.1%, XGBoost 10.5%, MatchOrdinalNet 8.6%, LightGBM 3.9%) chosen for production: achieves walk-forward SOTA log loss 0.9826 and 2024/25 holdout log loss 0.9861 (within 0.0153 of Bet365 market odds) with ECE 0.0292. [experiments/run_phase5d.py]
- Incorporated Phase 5 findings into core training and inference pipeline: 61-feature matrix in src/features/match_features.py and src/models/splits.py, MatchOrdinalNet in src/models/neural_net.py, ProductionEnsemble in src/models/ensemble.py, upgraded train_match_models.py, evaluate.py, and predict_fixture.py.
- Separate FastAPI backend (port 8000) and React + Vite + TypeScript + Tailwind CSS frontend for interactive match inference, custom fixtures, and model analytics.
- Refactor: cleanup: remove stale docs [.projectmem/summary.md]
- Daily delta ingestion pipeline with zero-redundant-request guarantee: HTTP HEAD validation against remote sources before scraping, updating 2025/26 (380 matches) and 2026/27 (40 matches through Sept 14, 2026, 2,320 total matches) with non-blocking FastAPI lifespan background sync. [src/data_collection/update_pipeline.py]
- Dynamic Premier League promotion and relegation handling: database queries identify 20 active 2026/27 clubs, 3 promoted clubs (Coventry, Hull, Ipswich), and 10 relegated clubs. UI groups clubs by optgroup with badges, while inference engine adds relegation_warning benchmarks for theoretical what-if historical simulations. [src/api/routes.py]
- Player transfer continuity across seasons: rolling player metrics (xG/90, xA/90, fatigue) follow player_id chronologically rather than club, while current squad composition syncs from players.csv current_team_id joined with latest rolling stats. [src/features/player_features.py]
- Retrained entire model hierarchy on 2020-2026 dataset (2,320 matches). Established 2025/26 season as official out-of-sample holdout test set (LogLoss 1.0426, ECE 0.0343, Macro F1 37.78% vs Bet365 36.52%). Expanded walk-forward validation to 5 folds with out-of-fold temperature calibration (T=1.0533). [src/models/splits.py]
- Pillar 6B completed: Evaluated Phase 6 ablation study on 2025/26 holdout test set. Enriched 67-feature spatial-tactical model achieves Holdout LogLoss 1.0389 (improving over 61-feature baseline 1.0438) with ECE 0.0414, confirming positive generalization signal from SoccerNet, SkillCorner, and StatsBomb priors.
- Phase 6 Complete: Spatial-Temporal Fusion, ONNX Acceleration, and Interactive Tactical Data Explorer
- Purged all mock/dummy data; replaced with 100% genuine dynamic features and real StatsBomb 360 tracking
- Redesign frontend style to remove AI-slop tells (beige background, cookie-cutter SaaS cards, tracked eyebrows, spaced em-dashes) into a modern broadcast matchroom terminal with Vercel React performance best practices.
- Commenced modern broadcast matchroom redesign and performance optimization conforming to anti-ui-slop, frontend-design, humanizer, and vercel-react-best-practices
- Rename product to Teamsheet and replace the broadcast-matchroom look with the 'Claim and Proof' world: near-white neutral scale, hairline rules instead of shadowed cards, Geist with tabular figures, solid ink primary buttons with a lime ring (#A3C43A) as the only accent, club kit colours as the only data colour; every model number shown beside its evidence. Supersedes the turf-green/chalk/gold broadcast aesthetic. [frontend/]
- Frontend visual system is Teamsheet 'Claim and Proof' (see DESIGN.md and .impeccable/design.json): near-white neutral scale, hairline rules, self-hosted Satoshi with tabular figures, lime ring as the only accent, club kit colours as the only team colour. Replaces the turf-green/chalk/gold broadcast aesthetic. [frontend/]
- Player-log source is Understat only (re-scraped via src/data_collection/understat_player_fetcher.py); FPL-Core-Insights is excluded because it only covers 2024-25 onward (no history), uses a different xG scale (~9-11% lower than Understat) and FPL ids. Revisit only if confirmed matchday squads (its lineups.csv has is_starting/formation) are needed later [src/data_collection/understat_player_fetcher.py]

## Notes
- limitation: we have NO real-time or historical injury/suspension data (FPL bootstrap gives only current status, no history; no free historical injury dataset found). Do not claim injury-aware predictions in UI/docs/slides; availability features must be described as start-rate/minutes based proxies only [src/features/match_features.py]
- New feature: feat: resumable Understat player-log fetcher; pipeline reports failures instead of swallowing them (#0005) [src/data_collection/understat_player_fetcher.py]
- FPL-Core-Insights (github.com/olbauday/FPL-Core-Insights, repo id 909878662, no licence set, attribution requested) covers only seasons 2024-25, 2025-26, 2026-27 - no history before 2024-25. 2024-25 vs our Understat (380 matches): all matched by date+teams, goals agree 98.7%, team xG corr 0.92 but FCI ~11% lower (1.505 vs 1.694 home), player rows identical in count (11,567), start_min==0 gives exactly 22 starters/match. Different xG models -> do not mix providers inside one feature. Understat schedule has no 2026/27 matches with data yet. Compared in scratchpad only, not in repo [src/data_collection/understat_player_fetcher.py]
- gotcha: build_all_features() does not emit the 6 spatial-tactical columns (added by a separate spatial_tactical_features.augment_match_features_file step) - a plain rebuild drops them and breaks test_api/leakage tests; update_pipeline now runs the augment step. Also *_expected_set_piece_score is near-constant in every season (2-4 distinct values, 4.6 in almost all matches) so it carries ~no signal [src/features/build_features.py]
- result after A2 data fix (existing production models, no retrain, 2025/26 holdout n=380): ensemble log loss 1.0426 -> 1.0355, argmax acc 49.2% -> 48.9% (never predicts draw); gap to B365 1.0185 now 0.0169 with paired-bootstrap 95% CI [-0.002,+0.034] (previously significant). LR(elo_diff only) still 1.0321 (better point estimate than ensemble); LR on all pre-lineup feats C=.05 went 1.327 -> 1.052, confirming train/serve drift from the dead lineup features. 2026/27 still has constant lineup features (no Understat data yet) [experiments/run_phase5d.py]
- New feature: feat: FPL-Understat player crosswalk and dated squad membership; predictor uses current squads only (#0004) [src/data_collection/update_pipeline.py]
- New feature: feat: pre-match squad pool and position-constrained Expected XI (#0006, #0004) [src/features/expected_xi.py]
- gotcha: running the pytest suite modifies tracked data files (data/predictions/upcoming_predictions.json and data/processed/football_pred.db, via fixture pipeline/API tests); restore with git checkout before data commits, and fix tests to use tmp paths when data/ leaves git [tests/test_fixture_pipeline.py]
- New feature: feat: holdout benchmark with market (pre-closing/closing, Bet365/average/Pinnacle), Elo and Poisson baselines, RPS and p [src/models/benchmark.py]
- honest 2025/26 holdout (retrained on leak-free features, 2026-10-11): ensemble 1.0413 LL / 0.2121 RPS, never predicts a draw; significantly worse than every full-coverage market (vs Bet365 pre-closing +0.0228 LL CI [+0.003,+0.041]; vs market avg closing +0.0296); NOT distinguishable from LR(elo_diff) 1.0322 (+0.0092, CI [-0.007,+0.025]) or time-decayed Poisson 1.0425 (xi=0.004 tuned on 2024/25). MatchOrdinalNet is overconfident (holdout 1.1906, worse than uniform) yet keeps 2.7% weight; its holdout LL equals the pre-retrain value to 4 dp - unexplained [docs/benchmark_2025_2026.md]

## Key files
- `.gitignore`
- `PLAN.md`
- `data/processed/availability.csv`
- `data/processed/football_pred.db`
- `data/processed/lineups.csv`
- `data/processed/match_labels.csv`
- `data/processed/matches.csv`
- `data/processed/odds.csv`
- `data/processed/player_labels.csv`
- `data/processed/player_match_stats.csv`
- `data/processed/players.csv`
- `data/processed/teams.csv`
- `data/raw/availability/fpl_availability_raw.csv`
- `data/raw/availability/fpl_bootstrap_raw.json`
- `data/raw/availability/fpl_player_fixture_history_raw.csv`
- `data/raw/availability/fpl_player_season_history_raw.csv`
- `data/raw/availability/fpl_players_raw.csv`
- `data/raw/availability/fpl_teams_raw.csv`
- `data/raw/football_data/E0_2021.csv`
- `data/raw/football_data/E0_2122.csv`

## Open questions
- None logged yet.
