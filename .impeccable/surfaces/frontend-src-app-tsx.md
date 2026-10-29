---
version: 1
slug: "frontend-src-app-tsx"
primary_target: "frontend/src/App.tsx"
related_targets: ["frontend/src/components/PredictorView.tsx","frontend/src/components/PredictionCard.tsx","frontend/src/components/FixturesView.tsx","frontend/src/components/DataExplorerView.tsx","frontend/src/components/BenchmarksView.tsx"]
---

# Surface: Premier Intelligence app (all four views)

Mode: Operate. Audience: football analysts and everyday Premier League followers. Job: understand a fixture quickly, then dig into archive, features and model accuracy. Constraint: no fabricated or placeholder values anywhere (user, 2026-10-06). User steer: bright and elegant; not generic SaaS, not dark terminal, not betting site, not dry academic.

## Direction contract

THESIS: Every number the model states sits beside the evidence that produced it. Refuses the card-grid dashboard of shadowed white tiles and pill toggles.

OWN-WORLD: Near-white neutral scale (#FAFAF9 to #0C0D0E), hairline rules instead of shadowed cards, one tight geometric sans (Satoshi, self-hosted) with tabular figures, solid ink primary buttons carrying a small lime ring (#A3C43A) as the only accent, club kit colours as the only data colour.

STORY: The visitor reads the verdict (most likely outcome, 1X2 strip filling exactly 100%), sees the proof next to it (Elo gap, form points, attack-vs-defence edge, expected margin), then scrolls to odds, players, archive and benchmarks.

FIRST VIEWPORT: Slim top bar: wordmark left, four text tabs, backend status right. Fixture selector as a single sentence-like row (home select, swap, away select, horizon segmented control, Predict button in ink). Below: left 7 columns the verdict, display-size outcome headline and big probability numerals over the 1X2 strip; right 5 columns the proof list in hairline rows.

FORM: Monochrome product-marketing canon, claim-and-proof pairing; bolder re-roll round 3 leader; seed key 41ad667b. Signature move: claim-and-proof pairing, plus selected rows pulling into focus while the rest drop back (Datamatics raise) and focused items expanding in place (Streaming raise).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Addendum 2026-10-28 (user request: landing page, explorer redesign)

- Views are now Home + four tools. Home (`frontend/src/components/HomeView.tsx`) is the Persuade-mode first viewport: display claim "Premier League forecasts that show their working.", Predict (lime ring) and Explore CTAs, and the next fixture as a claim card (probability numerals counting up, strip filling, proof rows). Below: next round, log-loss evidence as a dot plot against Bet365, and an index of the four tools. The predictor's first viewport, described above, now belongs to the Predictor tab.
- Data freshness left the page body: the navbar status dot opens a popover; full detail is in Explorer > Sources.
- Explorer: five tabs (Clubs, Players, Matches, Feature lab, Sources). Every chart states its takeaway, source and exact values (ChartFrame). Recharts 3.10.1, lazy-loaded.
- Motion: one boot moment (`Splash.tsx`), view-in on view change, unfold for in-place detail. See DESIGN.md Charts and Motion.
