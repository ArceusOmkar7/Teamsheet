# Data explorer expansion plan

> **Status 29 October 2026.** The explorer was rebuilt on 28 October as five tabs (Clubs, Players, Matches,
> Feature lab, Sources) in `frontend/src/components/explorer/`, backed by an expanded `src/api/explorer.py`
> (match statistics, cards, odds, squad values, 20 pre-match features). The current scope, what is left out
> on purpose and why are in [the handoff](HANDOFF.md); chart and motion rules are in `DESIGN.md`. The plan
> below is the 18 October history; still open from it: a richer FPL statistics mode. FotMob remains deferred.

Status updated 18 October 2026. The first usable explorer delivery implements
team/player comparisons, filters, supporting rows and full-filter export. The
broader expansion below remains partly planned. FotMob ingestion has not started.
The user selected a fan-first experience, with advanced options, and team/player
comparisons as the main entry point.

## Delivered and remaining

Delivered in this iteration:

- Read-only `/api/explorer` options/query endpoints backed by a versioned cache:
  8,040 unique matches and 68,517 eligible player observations, with selection
  coverage counts and historical club context.
- Teams and Players comparisons with bars in actual units, date-spaced observed
  total trends, goals-versus-xG scatter, profiles and observed appearance rows.
  The trends show observed totals, not rolling model inputs or forecasts.
- Season, club, full-name search, role, date, venue and minimum-minutes filters;
  compatible player totals/per90; paginated rows; full-filter CSV; and URL state
  for query filters and selected comparisons.
- Raw Understat xGChain/xGBuildup joined by stable player/match identity, plus
  accepted FPL profile/photo references, current club/position/status code/news,
  current FPL price and initials fallback. Snapshot metadata stays distinct from
  historical performance.
  A Haaland photo was verified to load in the browser.
- Removal of the arbitrary tactical-profile UI; its old endpoint returns HTTP 410.
  The legacy feature query now counts before pagination. The Euro freeze-frame
  demonstration remains separate from EPL comparisons.
- League rankings use the same filtered team aggregates, sorted by the requested
  metric. The coverage matrix shows results, xG and eligible player-row counts by
  season; it does not imply complete coverage of every statistic.
- `/api/explorer/analysis` exposes six registered calculated pre-match metrics,
  configurable axes and numeric ranges, the full matched scatter, histogram,
  quartile box/summary, exact supporting rows and matching CSV export.

Richer FPL statistics mode and flexible multi-provider datasets remain optional
future work. The target views and interaction details below include broader
multi-season and metric-specific coverage ambitions; they are not a claim that
every proposed control or chart has shipped. The coverage matrix currently reports
three coverage categories, and Advanced is limited to its six registered metrics.

Nine source-backed explorer tests, TypeScript checks and the final Vite build pass.
The tests include agreement of scatter, histogram, quartiles and CSV populations
when a y-axis value is missing. Desktop and a
390-pixel mobile viewport have been checked, including Advanced without page
overflow. Browser verification confirmed all 380 feature rows for 2025/26 and the
histogram, quartiles and coverage matrix. The normal backend needs a restart to load the new
routes. QA used the frontend on port 5174 and a backend on port 8001 with model
startup disabled, so an offline prediction-model indicator was expected there.

## Purpose and direction

Help a fan compare clubs and players, understand their form, then inspect the
matches behind a statistic. Preserve Teamsheet's existing Satoshi typography,
neutral reading surface, club colours, hairline rules and restrained lime accent.
This expands the current interface within its established visual system.

The first screen should offer Teams and Players, a season selector, searchable
comparison slots and useful comparison metrics. Follow those with a trend and the
supporting rows. League trends, match browsing and advanced analysis stay one step
away. Move the Euro 2024 freeze-frame demo into a clearly named separate section.
The main entry point should answer an EPL comparison question immediately.

## Verified local inventory

These counts describe local files inspected on 18 October, without downloading
new match results or changing the forecast ledger. They are not constants for UI code.

| Dataset | Observed scope | Explorer use and limits |
|---|---|---|
| `data/phase_b/history.csv` | 7,980 games, 2005/06 to 2025/26 | Results and odds archive; 4,534 accepted xG pairs, with season-specific coverage |
| `data/processed/matches.csv` | 2,340 games, 2020/21 to 2026/27 | Results, team xG, referees, venue and weather; current processed results end 12 October |
| Union of those match IDs | 8,040 distinct games; 2,280 overlap | One deduplicated archive; resolve shared fields with explicit source precedence |
| Football-Data combined CSV | 2,340 games | Team shots, shots on target, corners, fouls, cards, half-time scores and odds; individual market coverage varies |
| Processed player observations | 68,671 rows, 1,477 Understat players | Minutes, goals, assists, xG, xA, shots and key passes; 154 rows are quarantined from normal feature generation |
| Eligible player features | 68,517 rows, 1,474 players | Historical rolling form and derived model inputs; distinguish pre-match inputs from observed outcomes |
| Raw Understat player logs | Same 68,671 observations | Names and xGChain/xGBuildup are now joined into eligible explorer observations by stable player/match identity; own goals remain a source field, not a general UI promise |
| FPL bootstrap snapshot | 667 player profiles | Current identity, team, FPL position, price, status, photo reference and current-season FPL aggregates; not a historical roster |
| Team and match features | 4,680 team-game rows; 2,340 match rows | Elo, prior form, rest and schedule measures; formula proxies require explicit labels |
| StatsBomb sample | Two Euro 2024 matches | Shot freeze-frame demonstration; no EPL tracking archive |

Do not add the historical and processed counts together without removing overlap.
Do not interpret the larger result archive as equivalent player or xG coverage.
The raw `_new_raw` and canonical player CSVs contain the same observations at this
check; they must not be counted or ingested twice.

Player shots on target, passes, progressive carries, touches, tackles, interceptions,
duels and ratings are unpopulated in the processed player table. Attendance is
unpopulated in the match table. Schema columns alone do not make these available.
Team shots on target are available from Football-Data and are a separate statistic.
Optional cards and other raw fields require source/null checks before exposure.

## Target views

| View | Fan-facing questions | Visuals | Controls and detail |
|---|---|---|---|
| Teams | Which side creates more, concedes less or has better recent results? | Paired bars with actual units; goals versus xG trend; results strip; attack/defence scatter | Two clubs by default; season, dates, home/away, opponent and recent-games window; click a game to inspect it |
| Players | Who creates chances, gets minutes or finishes above their xG? | Comparison bars; goals/xG and assists/xA trends; xG/90 versus xA/90 scatter; minutes-by-game chart | Two to four players; search, club at the time, position/role, season, minimum minutes, totals/per90 and appearance window |
| Matches | What happened, and what did each side produce? | Score and xG comparison; team-stat bars; player appearance table | Full archive search, date range, club/opponent, venue side, result and optional score filters; link into the existing predictor |
| League and seasons | Who leads the selected metric, and how has it changed? | Ranked bars; season trends; goals or xG distributions; metric-by-team comparison matrix | Season, metric and minimum sample; show included matches and missing coverage beside rankings |
| Advanced | How do measured outcomes relate to model inputs? | Configurable scatter, histogram and box plot; pre-match feature table | Axis picker grouped by plain-language topics, outcome colour, numeric ranges, source and coverage; formulas on demand |
| Data coverage | What can I trust for this selection? | Season-by-statistic coverage matrix; source/run dates; excluded-row counts | Source, season, available fields, observed/calculated/projected distinction and missing-data reasons |

Keep model benchmarks on their existing page, linked from Advanced. Preserve the
Euro demo in its own labelled area, without implying its frames describe EPL games.
EPL shot maps, passing networks, heatmaps and running-distance maps need real event
or tracking coordinates and are outside the currently supported scope.

## How the interface should work

- Open on Teams comparison. Players is an equally visible switch. Use searchable
  full names and club/season context, rather than requiring IDs or three-letter codes.
- Start with a small set of football metrics: goals, goals conceded, xG and results
  for teams; minutes, goals, assists, xG and xA for players. Expose key passes,
  shooting, buildup and engineered features through topic selectors.
- Provide presets such as Goals versus xG, Chance creation and Recent form. Each
  preset sets real controls and can be edited; it does not generate a narrative claim.
- Keep season and date filters shared across the chart, summary, table and export.
  Display applied filters as removable chips with Reset. Use view-specific filters
  only where meaningful. Validate conflicting ranges and preserve URL state.
- Offer totals, per match and per90 only for compatible metrics. Show the denominator
  and sample. For per90 use `90 * sum(stat) / sum(minutes)`, not the mean of row rates.
  Zero minutes yields unavailable. A proposed 450-minute ranking threshold is a
  user-editable control, not a sourced football fact.
- Distinguish last five team matches from last five player appearances. A missing
  appearance row does not prove injury, non-selection or zero minutes.
- Use grouped bars for precise comparisons and lines for time. Prefer raw units to
  the existing arbitrary 0-100 radar. Percentiles, if offered, name the selected
  same-role/season peer group and minimum sample. Do not rank unlike roles by an
  invented overall quality score.
- Selecting a chart point highlights its source table row and opens match/player
  detail in place or in a responsive detail drawer. Show date, opponent, exact value,
  units, sample, provider and whether the value is observed or calculated.
- Every chart has a table alternative. Tooltips must work with keyboard focus,
  click/tap and Escape; colour is reinforced with labels and line/point styles.
- Desktop uses a comparison/chart area beside concise controls. Mobile stacks
  comparisons, keeps the main metric visible, and puts advanced filters in a drawer.
  Keep horizontal scrolling inside wide tables, not across the entire page.
- Handle initial loading, refresh with prior values, partial coverage, no history,
  unmatched identity, missing photo, source failure and no matching rows explicitly.
  Never turn unavailable statistics into zero or connect trend lines across missing data.

## FPL player information and photos

The project already fetches the official
[`bootstrap-static` endpoint](https://fantasy.premierleague.com/api/bootstrap-static/)
in `src/data_collection/availability_fetcher.py`. The cached JSON includes `id`,
`code`, names, `photo`, `team`, `element_type`, `now_cost`, `status`, news and
season aggregates. Extend the explorer profile response from this existing snapshot.

- Keep stable Understat identity for historical performance. Attach FPL metadata only
  through the accepted crosswalk. Use raw Understat names for former EPL players
  absent from the current FPL roster, with initials when no verified photo is available.
- Resolve the official photo asset from its reference and verify the asset convention
  during implementation. The `photo` value is a reference such as `154561.jpg`, not
  a complete URL. Load images lazily, reserve dimensions and handle failed images.
- Label `now_cost / 10` as FPL price. The existing `market_value` field stores that
  fantasy price; it must not appear as a real transfer valuation.
- Label FPL status/news with the snapshot time. Current status does not establish
  historical injury availability or introduce injury inputs into the prediction model.
- FPL season totals, scoring rules, positions and xG differ from Understat definitions.
  An optional FPL statistics mode can expose official fantasy points, price and current
  season aggregates. Keep provider and metric definitions visible; do not splice FPL
  totals or expected metrics into the Understat historical series.
- Bootstrap is a current snapshot. Per-match FPL history would need the separate
  element-summary endpoint and validation if it is added. Public access is verified;
  photo reuse and service conditions should be checked before distribution.

## Data and API work

Build a read-only explorer layer, separate from training and the pinned live evaluator.
Do not modify the registered model/source/evaluator files or original forecasts.

1. Add a metric catalogue: plain label, definition, units, provider, grain, valid
   aggregations, coverage, missing reason and observed/calculated/projected type.
2. Normalize results and team statistics at match/team grain. Deduplicate historical
   and recent games by verified keys, retain provenance, and report conflicts instead
   of silently resolving disagreeing dates or scores.
3. Build player identities from raw Understat names plus accepted FPL crosswalk links.
   Join `M_<game_id>` observations to verified game metadata; never join FPL and
   Understat IDs by stripping prefixes or using names alone. Respect quarantine.
   Historical club filters use the club in the observation, not today's FPL club.
4. Add server-side filtering, sorting, pagination and filtered aggregate endpoints.
   Compute total matched before pagination. Charts and CSV export use the full
   filtered selection, with explicit sampling/aggregation if rendering is bounded.
5. Expose options from actual data coverage, including older seasons/retired clubs.
   Today App passes only the processed seven-season list and 30-club catalogue;
   that will not cover the complete backfill.
6. Cache indexed read models by dataset version/hash. Invalidate after completed
   ingestion; do not rescan every CSV for every filter gesture. Cancel obsolete
   requests and keep previous results clearly marked while refresh is pending.

Suggested endpoint responsibilities: catalogue/options, team comparison/trends,
player search/profile/comparison, paginated match detail, filtered aggregates,
filtered CSV and coverage. Final path names should follow existing API conventions.
Source snapshots remain immutable and source completeness remains explicit.

## Defects and data limits

- Issue #0027 addressed in the explorer: arbitrary proxy profiles and misleading
  spatial units have been removed from its UI; the tactical-profile endpoint is
  retired with HTTP 410. Comparisons use observed, correctly oriented statistics.
- Issue #0028 addressed: legacy feature counts are computed before pagination;
  the new explorer supports paginated rows, full-filter aggregates and CSV export.
- Processed matchweek is assigned by chronological groups of ten games. Use dates
  as the reliable default; expose official gameweek only from a verified source.
- Validate weather provenance before treating all non-null rows as measurements.
  Keep inferred set-piece roles, captain defaults and other schema placeholders out
  of observed-data views. Computed points omit official deductions unless sourced;
  do not present an unadjusted results table as official league standings.

## Delivery sequence and acceptance

1. Data catalogue and query foundation, including issues #0027/#0028, source coverage,
   canonical joins and tests for duplicate counts, perspective, nulls and aggregation.
2. Teams and Players comparisons, real trends, search, profiles/FPL photo fallback,
   simple filters, metric explanations and supporting rows. This is the first usable delivery.
3. Complete archive and league exploration, linked details, full-filter export and URL state.
4. Advanced metric analysis, coverage matrix, validated xGChain/xGBuildup exposure and
   optional FPL-specific statistics. Retain the separate Euro demonstration.

Completion requires independently checked aggregates against source rows; correct
cross-provider identities and historical clubs; no duplicate matches; null/zero and
missing/observed distinctions; all matching rows reachable; export/filter agreement;
keyboard and touch-friendly charts; desktop and mobile browser checks; and passing
relevant backend tests, TypeScript checks and frontend build. Do not change training
weights or the frozen prospective protocol to implement this explorer.

FotMob is a separate later source assessment. Its current
[`robots.txt`](https://www.fotmob.com/robots.txt) has `Allow: /` and `Disallow: /api/*`
for the general user agent. Do not infer blanket API access from the root allowance.
When authorized, assess intended pages, fields, historical coverage, access conditions
and provider identity mappings, then build an isolated cached ingestion pilot before
considering any merge. Existing explorer work does not depend on that source.
