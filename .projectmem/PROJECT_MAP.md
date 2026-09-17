# Project Map - football_pred

## Project purpose
End-to-end machine learning and deep learning system predicting English Premier League team match outcomes (1X2 probabilities, goal difference) and player performance (minutes, fantasy score, goal involvement) by fusing team context, player availability, and Expected XI lineup aggregations.

## Stack
- Language: Python >= 3.12, TypeScript
- ML / DL: PyTorch, LightGBM, XGBoost, CatBoost, Scikit-learn, SciPy
- Backend: FastAPI, Uvicorn, Pydantic
- Frontend: React, Vite, TypeScript, Tailwind CSS, Lucide React
- Data Processing: Pandas, NumPy, PyArrow, SQLite3
- Scraping & APIs: Requests, Requests-Cache, BeautifulSoup4, LXML, SoccerData, Open-Meteo
- Testing: PyTest
- Fuzzy Matching: RapidFuzz

## Entry points
- `src/api/main.py` — FastAPI server serving REST endpoints on port 8000
- `frontend/` — React + Vite + TypeScript web application on port 5173
- `src/models/predict_fixture.py` — CLI & Python API for match outcome probabilities, fair odds, and player performance cards
- `src/models/train_nn_kfold.py` — Runs walk-forward validation, temperature scaling calibration, and training for PyTorch multi-task neural networks
- `src/models/run_phase4.py` — Orchestrates baseline models and ML benchmarking suite (Logistic Regression, LightGBM, XGBoost)
- `src/features/build_features.py` — Builds and materializes team, player, and match feature sets
- `src/preprocessing/build_schema.py` — Assembles normalized relational tables and populates `football_pred.db`

## Structure
- `data/` — raw and processed datasets
  - `data/raw/` — ingested data from external providers
    - `data/raw/football_data/` — historical match scores, referees, and bookmaker odds (E0 CSVs)
    - `data/raw/stats/` — Understat advanced match and player match logs (xG, xA, shots)
    - `data/raw/availability/` — Fantasy Premier League (FPL) bootstrap, player statuses, and injuries
    - `data/raw/weather/` — Open-Meteo historical stadium weather data (temp, rain, wind)
  - `data/processed/` — cleaned, schema-aligned relational CSVs and SQLite database
    - `data/processed/football_pred.db` — SQLite database with indexed tables
    - `data/processed/matches.csv` — 1,900 EPL matches across 5 seasons (2020/21 - 2024/25)
    - `data/processed/players.csv` — player master profiles, roles, and market values
    - `data/processed/teams.csv` — team metadata and stadium coordinates
    - `data/processed/player_match_stats.csv` — 55,174 individual player match logs
    - `data/processed/lineups.csv` — starting XI and bench appearance data
    - `data/processed/availability.csv` — player injury and suspension statuses
    - `data/processed/odds.csv` — Bet365 opening/closing odds and implied probabilities
    - `data/processed/match_labels.csv` — target labels (H/D/A, goal diff, over/under 2.5)
    - `data/processed/player_labels.csv` — target labels (plays, minutes, performance score, goal involvement)
    - `data/processed/team_features.csv` — 3,800 team-match form, rest, and rolling stats
    - `data/processed/player_features.csv` — 55,174 player rolling metrics, z-scores, and exposure rates
    - `data/processed/match_features.csv` — combined match features (Elo, form, Expected XI aggregations)
- `models/` — persisted production models and calibration checkpoints
  - `models/match_mlp_pre_lineup.pt` — PyTorch MatchMLP pre-lineup (T-24h Expected XI) model weights
  - `models/match_mlp_conf_lineup.pt` — PyTorch MatchMLP confirmed starting XI (T-60min) model weights
  - `models/player_mlp.pt` — PyTorch PlayerMLP multi-task model weights
  - `models/scaler_match_pre.joblib` / `scaler_match_conf.joblib` / `scaler_player.joblib` — StandardScaler fits
  - `models/calibrator_match_pre.pt` / `calibrator_match_conf.pt` — learned TemperatureScaler states
  - `models/model_metadata.json` — feature definitions, best configurations, and holdout evaluation metrics
- `src/` — application source code
  - `src/data_collection/` — ingestion fetchers for external sources
    - `src/data_collection/football_data_fetcher.py` — downloads and parses football-data.co.uk CSVs
    - `src/data_collection/fbref_understat_fetcher.py` — scrapes Understat team & match stats
    - `src/data_collection/match_logs_fetcher.py` — extracts granular player match performance logs
    - `src/data_collection/availability_fetcher.py` — fetches FPL API player rosters and injuries
    - `src/data_collection/weather_fetcher.py` — fetches stadium-level weather from Open-Meteo
  - `src/preprocessing/` — entity resolution and schema assembly
    - `src/preprocessing/entity_resolver.py` — standardizes club names and player identifiers to canonical IDs
    - `src/preprocessing/build_schema.py` — normalizes raw inputs into relational tables and SQLite DB
  - `src/features/` — leak-free feature engineering pipelines
    - `src/features/elo.py` — dynamic match-by-match Elo rating calculation with goal margin scaling
    - `src/features/team_features.py` — rolling form, fatigue, rest days, and cold-start team priors
    - `src/features/player_features.py` — exposure-weighted per-90 rates, 7-role z-scores, and fatigue features
    - `src/features/match_features.py` — Expected XI and Confirmed XI lineup aggregation features
    - `src/features/build_features.py` — end-to-end feature generator writing processed CSVs
  - `src/models/` — modeling, baselines, and evaluation
    - `src/models/splits.py` — strict chronological train/val/test and walk-forward data splits
    - `src/models/metrics.py` — Log Loss, Brier score, RPS, Accuracy, Macro F1, Spearman rank correlation, Top-K precision
    - `src/models/baselines.py` — benchmark baselines (Majority class, Elo, Form, Odds, Position/Rolling player averages)
    - `src/models/train_match_models.py` — Logistic Regression, LightGBM, and XGBoost match outcome models with ablation testing
    - `src/models/train_player_models.py` — Ridge, LightGBM, and XGBoost player performance regressors and classifiers
    - `src/models/calibration.py` — probability calibration (TemperatureScaler, IsotonicProbabilityCalibrator, ECE metric)
    - `src/models/neural_net.py` — PyTorch multi-task MatchMLP and PlayerMLP architectures
    - `src/models/predict_fixture.py` — end-to-end fixture prediction engine and prediction card formatter
    - `src/models/train_nn_kfold.py` — walk-forward validation, probability calibration, and training for PyTorch neural models
    - `src/models/evaluate.py` — evaluation orchestrator computing comprehensive performance metrics
    - `src/models/run_phase4.py` — runner script executing Phase 4 baseline and ML benchmarks
  - `src/api/` — FastAPI REST API endpoints
    - `src/api/main.py` — application setup, CORS middleware, and lifespan model caching
    - `src/api/routes.py` — endpoints for health, teams, fixtures, predictions, and model overview
    - `src/api/schemas.py` — Pydantic request and response schemas
  - `src/utils/` — utilities and configuration
    - `src/utils/config.py` — central directory paths, league settings, and season definitions
- `frontend/` — Single Page Application (React + Vite + TypeScript + Tailwind CSS)
  - `frontend/src/App.tsx` — shell layout and tab orchestrator
  - `frontend/src/api.ts` — typed client API requests
  - `frontend/src/types.ts` — TypeScript contracts
  - `frontend/src/components/Navbar.tsx` — sticky header with live backend status indicator
  - `frontend/src/components/PredictorView.tsx` — custom matchup inference interface with presets
  - `frontend/src/components/PredictionCard.tsx` — match outcome probabilities, goal margin, fair odds, and player projections
  - `frontend/src/components/FixturesView.tsx` — filterable database fixture explorer with 1-click inference
  - `frontend/src/components/BenchmarksView.tsx` — model architecture holdout benchmarks vs Bet365 market baseline
- `tests/` — automated test suite
  - `tests/test_api.py` — integration tests for FastAPI backend endpoints
  - `tests/test_calibration.py` — tests ECE calculation, TemperatureScaler convergence, and IsotonicRegression calibration
  - `tests/test_feature_leakage.py` — strict anti-leakage, temporal consistency, and shape validation
  - `tests/test_inference.py` — validates FixturePredictor initialization, prediction generation, and prediction card rendering
  - `tests/test_models.py` — tests model split boundaries, probability simplex constraints, and metric correctness
  - `tests/test_neural_net.py` — validates PyTorch MLP forward/backward passes and output dimensions
- `docs/` — architectural documentation
  - `docs/deep_learning_architecture_guide.md` — deep learning system design and training guide

## Relationships
- `src/data_collection/` scripts fetch raw data into `data/raw/`
- `src/preprocessing/entity_resolver.py` resolves naming discrepancies across raw data providers
- `src/preprocessing/build_schema.py` reads `data/raw/`, applies `entity_resolver.py`, and writes `data/processed/*.csv` and `data/processed/football_pred.db`
- `src/features/elo.py` computes dynamic team ratings consumed by `src/features/team_features.py` and `src/features/match_features.py`
- `src/features/player_features.py` computes rolling per-90 metrics and role-relative z-scores from `data/processed/player_match_stats.csv`
- `src/features/match_features.py` aggregates Expected XI and Confirmed XI player features from `player_features.py` with team features from `team_features.py`
- `src/features/build_features.py` orchestrates the entire feature pipeline and saves `team_features.csv`, `player_features.csv`, and `match_features.csv`
- `src/models/splits.py` loads `match_features.csv` and `player_features.csv` into chronological time-split matrices
- `src/models/train_match_models.py` trains baseline and ML classifiers using matrices from `splits.py` and evaluates via `metrics.py`
- `src/models/train_player_models.py` trains regression and classification models for player performance using `splits.py`
- `src/models/neural_net.py` defines PyTorch multi-task models instantiated and trained by `src/models/train_nn_kfold.py`
- `tests/test_feature_leakage.py` asserts temporal integrity and absence of future lookahead in all feature tables
