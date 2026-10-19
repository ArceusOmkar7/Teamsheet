# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Football analysts and everyday Premier League followers. They come to understand a fixture: who is likely to win, by how much, why the model thinks so, and which players matter. Analysts go further into the archive, the engineered features, and the model's measured accuracy.

## Product Purpose

Teamsheet is a Premier League match-prediction engine. For any pairing of clubs it returns calibrated 1X2 probabilities, model fair odds, expected goal difference, over/under 2.5 goals, and projected player impact, at two horizons: pre-lineup (24h before kick-off) and confirmed lineup (1h before). Success is a reader who trusts the numbers because they can see where they come from.

## Positioning

A leak-free, walk-forward-validated ensemble (CatBoost, XGBoost, LightGBM, MatchOrdinalNet, temperature-scaled) benchmarked on an untouched holdout season against bookmaker odds (Bet365 and market-average, pre-closing and closing; see docs/benchmark_2025_2026.md). On 2025/26 it trails the market and does not beat a one-feature Elo model. No tracking or video data feeds the match model, and there is no injury data. Calibration, not hype, is the claim.

## Operating Context

Four views: Match predictor, Fixtures archive (actual score vs xG, open any match in the predictor), Data explorer (team/player comparisons, observed trends, league rankings, registered feature analysis, season coverage, supporting rows and CSV export, plus a separate Euro freeze-frame demo), Model benchmarks (holdout metrics table). Backend is a local FastAPI service at `/api`. The explorer uses a read-only, versioned data cache and restores its filters and selected comparisons from the URL.

## Capabilities and Constraints

- React 19 + Vite + Tailwind 3; lucide-react icons.
- All numbers on screen must come from the API or be computed from API data. No fabricated, derived-to-look-real, or placeholder values (user requirement, 2026-10-06).
- Club colours come from `frontend/src/utils/teamUtils.ts`.

## Brand Commitments

- Product name: **Teamsheet** (user, 2026-10-06). Replaces the earlier working name "Premier Intelligence".

## Evidence on Hand

- Real benchmark numbers via `/api/models/overview` (holdout 2025/26, 380 matches).
- StatsBomb 360 open-data freeze frames from two Euro 2024 matches via `/api/data/freeze-frames` (demo only; not Premier League, not a model input).
- Player profiles use verified FPL photo references through accepted identity links, with initials when a photo is absent or fails to load. Current FPL club, position, status code, news and fantasy price belong to the dated snapshot; they do not describe historical appearances or transfer value. No club crests or testimonials are supplied; do not invent them.
- The explorer currently covers 8,040 deduplicated matches and 68,517 eligible player observations. Coverage counts follow the current selection; match, xG and player coverage differ.
- Advanced analysis supports six registered pre-match metrics with configurable axes/ranges, scatter, histogram and quartile box/summary. Coverage shows season counts for results, xG and eligible player observations. A richer FPL statistics mode and flexible multi-provider datasets remain optional future work.

## Product Principles

1. Show the evidence beside the number.
2. Nothing on screen that the system did not actually produce.
3. A fixture reads in seconds; the depth is there for those who dig.
4. Football first, machine learning second: speak the language of the match.
