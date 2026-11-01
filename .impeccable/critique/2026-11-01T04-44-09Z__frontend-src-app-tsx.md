---
target: whole web app, especially Data Explorer
total_score: 28
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 3
target_identity: "file:C:\\Users\\hp\\Documents\\Projects\\football_pred\\frontend\\src\\App.tsx"
target_fingerprint: "sha256:b4248f59b64998acba116bf34cebcfd2a82b7fd148465ca9a544f1a1703f1e56"
target_path: "C:\\Users\\hp\\Documents\\Projects\\football_pred\\frontend\\src\\App.tsx"
timestamp: 2026-11-01T04-44-09Z
slug: frontend-src-app-tsx
---
## Design Health Score

| # | Heuristic | Score | Key issue |
|---|---|---:|---|
| 1 | Visibility of system status | 3 | Queries indicate loading, but expensive transitions have little explanatory feedback. |
| 2 | Match system / real world | 3 | Strong football language; “v market”, “odds Elo”, and “Feature lab” need clearer orientation. |
| 3 | User control and freedom | 3 | URL-persisted filters and resets work, but selections are fragmented. |
| 4 | Consistency and standards | 4 | Shared controls, table expansion, chart frames, kit strips, and spacing are coherent. |
| 5 | Error prevention | 3 | Constrained controls prevent invalid input; analysis choices are easy to misread. |
| 6 | Recognition rather than recall | 3 | Definitions help, but users must infer which of eight tabs answers their question. |
| 7 | Flexibility and efficiency | 2 | URLs and exports are useful; no evident comparison workspace, keyboard jump, or saved views. |
| 8 | Aesthetic and minimalist design | 2 | Individual panels are clean, but the Explorer is dense as a whole. |
| 9 | Error recovery | 3 | Errors and retries are clear; one FotMob error leaks an implementation command. |
| 10 | Help and documentation | 2 | Local explanations are good, but there is no brief guide to using the archive. |
| **Total** | | **28/40** | **Good foundation; information architecture needs simplification.** |

## Design Specificity Verdict

Teamsheet feels authored for football analysis rather than generic SaaS. The “claim and proof” system, kit markers, market-expectation treatment, neutral visual field, and cautious source language create a distinctive and trustworthy product. The weak point is not the visual system; it is that the Explorer exposes its data domains and capabilities before it exposes a user’s question.

The deterministic scan returned **0 findings** for `frontend/src/App.tsx`. That is consistent with the review: no obvious generic UI pathology, but a meaningful information-architecture and cognitive-load problem. Browser evidence and overlay injection were unavailable: `agent-browser` is absent, the local Vite process had no active NVM Node version, and FastAPI did not bind to port 8000.

## Overall Impression

Home and Predictor give an answer, then show proof. Explorer currently asks the visitor to become an analyst before it gives them an answer. The most valuable redesign is a question-led Explorer with progressive disclosure, not a visual reskin.

## What’s Working

- The restrained visual system—hairlines, near-white surfaces, kit colour, and inline detail—is excellent for serious analysis.
- Match rows make a coherent story from score, xG, market expectation, upsets, and expanded detail.
- Responsible explanatory copy around sources, margins, definitions, and no-data states supports trust.

## Priority Issues

- **[P1] Eight peer-level Explorer tabs obscure the first decision.** Visitors arrive with “Who is in form?” or “What happened in this match?”, not the names of data domains. Reframe around `Season & clubs`, `Players`, and `Matches`; move Match centre, Shot map, and Profiles into an `Investigate` layer or reach them from relevant rows. Keep Sources and the research view quieter.
- **[P1] The default posture is configuration-first.** Several panels present four to seven controls before a clear answer. Start every main destination with one useful default story (current table, player leaders, latest results), then place dates, role, venue, range, and chart controls under one consistent `Adjust analysis` disclosure.
- **[P1] Shot exploration is visually noisy by default.** Start with density, zones, or a club comparison; make `Every shot` an explicit inspection state after a user narrows the question.
- **[P2] `Feature lab` uses implementation language.** Rename its entry point `What shaped the forecast?`, lead with guided questions, and retain full feature selection as advanced analysis.
- **[P2] Comparison is fragmented.** Introduce a small persistent comparison tray (up to four clubs or players) so selection, charts, profiles, and export share one context.

## Persona Red Flags

- **Alex, analyst:** Exports and URL state are helpful, but comparison requires repeated selections and reconfiguration. The tray, keyboard search/jump, and saved views would cut repeat work.
- **Jordan, first-timer:** `Feature lab`, `v market`, and the distinction among Match Centre, Shot map, and Profiles are not obvious. Question-led labels beat more explanatory prose.
- **Sam, accessibility-dependent:** Tables and labels look promising, but dense expandable rows, chart tooltips, selection recession, and visual-only strips need a keyboard and screen-reader audit.
- **Casey, mobile:** Horizontal tabs plus filter stacks plus deep expanding rows create too much top-of-screen interaction. A compact `Explore by…` launcher would make the mobile entry point clearer.

## Minor Observations

- Replace user-facing commands in FotMob error copy with a plain-language availability message and a route back to another Explorer view.
- Standardize panel controls behind one `Adjust analysis` affordance.
- Add a brief Explorer orientation state before showing all tabs.

## Questions to Consider

- If a casual supporter could only have three Explorer questions, what would they be?
- Should Match Centre, Shot map, and Profiles be destinations, or details reached from a match, club, or player?
- Can the Explorer make one useful claim before it exposes a filter?
