# projectmem - football_pred

_Last updated: 2026-09-16_

## Project purpose
End-to-end machine learning and deep learning system predicting English Premier League team match outcomes (1X2 probabilities, goal difference) and player performance (minutes, fantasy score, goal involvement) by fusing team context, player availability, and Expected XI lineup aggregations.

## Recent issues
- No issues logged yet.

## Decisions
- Dual-level prediction hierarchy combining team-level match outcome probabilities (1X2, goal difference) with individual player-level performance and availability predictions [src/models/]
- Strict chronological time-based splits (Train 2020-2023 [1140 matches], Val 2023/24 [380 matches], Holdout Test 2024/25 [380 matches]) and walk-forward validation with zero temporal leakage [src/models/splits.py]
- Dual-mode feature inference supporting pre-lineup T-24h (Expected XI probability-weighted aggregations) and post-lineup T-60min (Confirmed starting XI aggregations) feature sets [src/features/match_features.py]
- Deterministic canonical entity resolution mapping disparate naming conventions across Football-Data, Understat, and FPL into 3-letter team codes and unified player IDs [src/preprocessing/entity_resolver.py]
- Custom 7-role positional taxonomy (GK, CB, FB_WB, DM, CM, AM_WING, ST_CF) with role-relative expanding z-scores for context-aware player evaluation [src/features/player_features.py]
- Multi-task PyTorch neural architectures (MatchMLP and PlayerMLP) sharing feature representations to simultaneously predict discrete classification and continuous regression targets [src/models/neural_net.py]

## Notes
- Complete Phase 3: Context-aware feature engineering pipeline with Elo, exposure weighting, expanding role z-scores, Expected XI aggregations, and anti-leakage test suite
- Add explanatory comments for cold-start priors in team_features.py and create comprehensive data_dictionary.md
- Complete Phase 4: Baseline Models and Machine Learning Benchmarking suite with ablation study on 2024/25 holdout test set
- feat(models): implement leak-free walk-forward validation and dual-mode neural networks (T-24h and T-60min)
- gotcha: temporal feature engineering must strictly compute statistics on prior matches (t < T); rolling aggregations without shift(1) leak future target outcomes [src/features/]
- gotcha: newly promoted clubs and incoming transfers have insufficient historical matches (<5), requiring cold-start league priors to avoid degenerate rolling feature values [src/features/team_features.py]
- gotcha: lineup aggregations differ fundamentally between T-24h (expected probability-weighted XI) and T-60min (confirmed XI); evaluating pre-match models on confirmed lineups causes severe operational distribution shift [src/features/match_features.py]
- lesson: adding Expected XI lineup aggregations to LightGBM reduces Log Loss from 1.0117 to 1.0028 (+0.88%) and boosts test accuracy from 52.63% to 54.21% (+1.58%) over team-only form models [src/models/train_match_models.py]
- gotcha: match joining across Understat and Football-Data must account for differing date timestamps on rescheduled fixtures; join on canonical team pairs within a +/- 1 day window [src/preprocessing/build_schema.py]
- gotcha: on Windows, pjm CLI commands emitting unicode symbols require PYTHONIOENCODING=utf-8 in PowerShell to prevent cp1252 charmap UnicodeEncodeError [cli]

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
