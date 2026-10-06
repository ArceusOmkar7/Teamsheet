# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Football analysts and everyday Premier League followers. They come to understand a fixture: who is likely to win, by how much, why the model thinks so, and which players matter. Analysts go further into the archive, the engineered features, and the model's measured accuracy.

## Product Purpose

Teamsheet is a Premier League match-prediction engine. For any pairing of clubs it returns calibrated 1X2 probabilities, model fair odds, expected goal difference, over/under 2.5 goals, and projected player impact, at two horizons: pre-lineup (24h before kick-off) and confirmed lineup (1h before). Success is a reader who trusts the numbers because they can see where they come from.

## Positioning

A leak-free, walk-forward-validated ensemble (CatBoost, XGBoost, LightGBM, MatchOrdinalNet, temperature-scaled) benchmarked on an untouched holdout season against Bet365 closing odds, with spatial-tactical features from StatsBomb 360 freeze frames fused into the match model. Calibration, not hype, is the claim.

## Operating Context

Four views: Match predictor, Fixtures archive (actual score vs xG, open any match in the predictor), Data explorer (freeze-frame shot inspector, club tactical profile comparison, feature filters, scatter, feature table with CSV export), Model benchmarks (holdout metrics table). Backend is a local FastAPI service at `/api`.

## Capabilities and Constraints

- React 19 + Vite + Tailwind 3; lucide-react icons.
- All numbers on screen must come from the API or be computed from API data. No fabricated, derived-to-look-real, or placeholder values (user requirement, 2026-10-06).
- Club colours come from `frontend/src/utils/teamUtils.ts`.

## Brand Commitments

- Product name: **Teamsheet** (user, 2026-10-06). Replaces the earlier working name "Premier Intelligence".

## Evidence on Hand

- Real benchmark numbers via `/api/models/overview` (holdout 2025/26, 380 matches).
- Real StatsBomb 360 freeze frames via `/api/data/freeze-frames`.
- No club crests, player photos, or testimonials exist; do not invent them.

## Product Principles

1. Show the evidence beside the number.
2. Nothing on screen that the system did not actually produce.
3. A fixture reads in seconds; the depth is there for those who dig.
4. Football first, machine learning second: speak the language of the match.
