# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Football analysts and everyday Premier League followers. They come to understand a fixture: who is likely to win, by how much, why the model thinks so, and which players matter. Analysts go further into the archive, the engineered features, and the model's measured accuracy.

## Product Purpose

Teamsheet is a Premier League match-prediction engine. For any pairing of clubs it returns calibrated 1X2 probabilities, model fair odds, expected goal difference, over/under 2.5 goals, and projected player impact. The predictor offers two horizons (24h and 1h before kick-off); match probabilities are the same at both because the match model uses only ratings, and line-ups affect player projections only. Success is a reader who trusts the numbers because they can see where they come from.

## Positioning

Since 2026-10-28 the production match model is an odds-Elo Poisson score matrix (`src/models/score_model.py`, persisted in `models/score_model.json`): an Elo rating moved toward what Bet365 pre-closing odds implied for each past match (k 120, no home bonus) and, since 2026-10-29, a second Elo moved toward each past match's home share of shots on target (k 40, no home bonus; Football-Data HST/AST), feeding home and away goal rates with a fitted draw inflation (0.089), fitted on 7,220 matches from 2007/08 to 2025/26. The score model was chosen in pre-registered experiment b2-09 and replaced the CatBoost/XGBoost/LightGBM/MatchOrdinalNet ensemble, which remains only as a benchmark row; the shots-on-target Elo was added after pre-registered b2-16 (-0.0013 [-0.0025, -0.0001] log loss over 2010/11-2024/25, a small gain). On the untouched 2025/26 holdout (380 matches, docs/benchmark_2025_2026.md) it scores log loss 1.0201 against Bet365 pre-closing 1.0185 (difference +0.0016 [-0.0099, +0.0124], not detectable), the odds-Elo-only score model 1.0217, the previous ensemble 1.0402 and a one-feature Elo logistic regression 1.0322; closing odds remain better (Bet365 closing 1.0131). No tracking or video data feeds the match model, and there is no injury data. Calibration, not hype, is the claim.

## Operating Context

A Home landing view (the claim, the next fixture and the next round from the FPL snapshot with sourced kick-off times, the held-out log loss beside Bet365, and an index of the tools) and four tools: Match predictor, Fixtures archive (actual score vs xG, open any match in the predictor), Data explorer (eight tabs: Clubs with league table, points race, points versus market expectation, attack v defence and club profiles; Players with leaders, finishing against xG and profiles; Matches with every result beside its market odds, biggest upsets and a full match sheet; Feature lab with grouped pre-match features and results by feature band; Sources with freshness, coverage by season and the separate Euro freeze-frame demo; and, from FotMob since 29 Oct 2026, Match centre with every shot, the xG race, line-ups, events and team statistics, Shot map with every league shot since 2020/21, and Profiles for players, coaches and clubs), Model benchmarks (holdout metrics table). Data freshness lives behind the navbar status dot and in Explorer > Sources, not in the page body. Backend is a local FastAPI service at `/api`. The explorer uses a read-only, versioned data cache and restores its filters from the URL.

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
- The explorer covers 8,060 deduplicated matches (2005/06 to 2026/27, results to 2026-10-25) and 69,125 eligible player observations (2020/21 onward), checked 2026-10-29. Football-Data match statistics and Bet365 pre-closing odds cover every season; market average and Bet365 closing odds start in 2019/20, Pinnacle closing in 2012/13, Understat xG in 2014/15, kick-off weather in 2020/21. Attendance is not populated and is not shown. Coverage counts follow the current selection.
- Transfermarkt squad values (latest valuation before each club's first match of a season) are shown per club-season. Player-level market values are not shown: there is no verified Transfermarkt-Understat player link yet.
- The Feature lab offers 20 grouped pre-match features from 2020/21 (strength incl. the production odds-Elo gap, market, recent form, schedule) with results by feature band, a relationship scatter and a distribution. Lineup composite scores and the six spatial proxy columns are excluded. A richer FPL statistics mode remains optional future work.

## Product Principles

1. Show the evidence beside the number.
2. Nothing on screen that the system did not actually produce.
3. A fixture reads in seconds; the depth is there for those who dig.
4. Football first, machine learning second: speak the language of the match.
