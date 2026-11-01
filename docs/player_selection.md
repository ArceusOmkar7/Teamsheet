# Player selection and projections

The player card now uses a FotMob selection model, rather than ranking players by minutes conditional on appearing. The previous rule could rank two goalkeepers equally at 90 minutes and pick the backup by player ID.

## Data and chronology

`src/models/player_selection.py` reads FotMob league matches, starting lineups, substitutes and measured minutes from 2020/21 onward. In training, a candidate enters a club's pool after their first recorded squad inclusion. Each subsequent club match supplies an observation, including unused substitutes and players absent from the squad. A player moves clubs when observed in another club's squad; pools expire after 200 days without squad inclusion. Retrospective career spells, current injury lists, future lineups and same-day outcomes are excluded from training predictors. Live candidates additionally pass the eligibility checks below.

Features describe earlier starts, appearances, bench selections, minutes, recency, club match counts, position, rest and observed performance history. All matches on a date are forecast before that date's observations enter the training history. Missing measured minutes remain missing on an appearance; known nonappearances have zero minutes.

The LightGBM classifier estimates three mutually exclusive outcomes: no appearance, substitute appearance and start. Therefore starting probability cannot exceed appearance probability. The position-constrained XI ranks starting probability, then appearance probability; it requires one available goalkeeper and at least three defenders.

## Evaluation

Weights fit on 2020/21–2023/24. Model choices use 2024/25. The saved weights are evaluated on 2025/26 without a subsequent refit. This is a retrospective evaluation, not a new prospective trial. Source hashes, artifact hashes and complete results live in `models/player_selection_report.json`.

2025/26 results on 23,347 past-known player candidates:

| Metric | New layer | Baseline |
|---|---:|---:|
| Three-class log loss | 0.5356 | 0.7402, recent five-match rates |
| Starting Brier score | 0.1005 | 0.1288, recent rates |
| Appearance Brier score | 0.1055 | 0.1306, recent rates |
| Actual starters in predicted XI | 8.81 / 11 | 8.74 / 11, previous-XI rule |
| Minutes RMSE | 24.68 | 27.70, recent team-match minutes |
| Minutes MAE | 16.51 | 16.24, recent team-match minutes |

XI scores above cover 757 nonempty team pools. Counting the three empty promoted-club pools as zero gives 79.80% starter recall across all 760 team-matches. Candidate pools cover 98.96% of actual starters. The paired match-level bootstrap 95% interval for recall improvement over the previous-XI rule is +0.26 to +1.04 percentage points. This comparison tests a small lineup improvement; it does not establish perfect squad coverage or injury awareness.

Minutes combine start/substitute probabilities with separate conditional minutes estimates. Validation retained the rolling conditional average for starters and LightGBM for substitutes. RMSE improves while MAE is slightly worse: expected minutes account for uncertainty rather than always following the recent lineup.

## Contribution and goal involvement

The validated Understat appearance-conditional contribution and goal-involvement models remain in use, through accepted FotMob–Understat links. Their predictions are multiplied by FotMob appearance probability. The contribution index remains minutes/90 + 4×goals + 3×assists + 0.2×shots + 0.5×key passes, not FPL points.

FotMob attacking fields are incomplete for goalkeepers and zero-event appearances. Training a new contribution target only on complete FotMob rows would bias it toward shot-taking outfield players. Missing links or recent Understat history therefore produce unavailable contribution/GI values, while selection and minutes remain available.

On the explicitly linked 2025/26 cohort (14,208 of 23,347 candidate rows), appearance weighting reduces contribution MAE from 1.2836 to 0.8802 and goal-involvement Brier score from 0.0773 to 0.0732. These figures include known nonappearances as zero and exclude unmeasured appearances. They describe the current accepted-link cohort, not all historical players.

## Running and limitations

### Live squad and availability checks

`src/models/player_eligibility.py` applies evidence before XI selection, separately from the learned probabilities:

- Each FotMob team refresh records an immutable full-squad page in `data/raw/fotmob/roster_snapshots/<team>/<capture-time>.json.gz`. A current XI uses this roster as a whitelist, so players no longer registered with the club are removed even if they have recent league appearances. New roster members enter with explicit cold-start features and no invented appearance history.
- Recorded injuries and suspension flags remove players from the candidate set. Latest complete pre-kickoff match snapshots supply fixture-specific unavailable lists, including suspensions. A later empty list clears an earlier absence; a newer squad injury status supersedes an older match injury list. Expected return text alone never declares a player fit.
- For a scheduled pairing, the matching fixture's availability takes priority. A hypothetical custom pairing can use the club's next recorded league fixture, with that scope disclosed in the card. Suspensions from unrelated fixtures are never applied to historical predictions.
- Captures must exist at the forecast's information cutoff and precede kickoff for match availability. Full-squad and availability evidence expires after seven days; upcoming fixture coverage extends ten days. Missing, stale or invalid current rosters withhold the XI instead of falling back to an obsolete squad. Missing fixture coverage is disclosed without claiming all players are available.
- If every recorded goalkeeper is unavailable, the live XI is withheld instead of displaying eleven outfield players.
- Historical predictions retain their historical pools and only use dated evidence that was already known. Today's squad and injury flags are never backfilled into the 2025/26 benchmark. The retrospective metrics above evaluate the learned selection layer, not today's eligibility filters.

`python -m src.data_collection.fotmob_fetcher --squads` refreshes current squad captures without rerunning the historical scrape. `--snapshot 10` captures upcoming injury/suspension lists. `run.py` records rosters during its existing FotMob team refresh, captures ten days of upcoming availability and rebuilds both prediction horizons. Eligibility detects new captures on subsequent predictions without a restart; refreshing the full performance/lineup history still requires reloading the backend. Cached player XIs are withheld if their evidence version changed, their roster captures expired or they predate eligibility metadata. Match probabilities remain available while player cards await regeneration.

The API's `player_eligibility` reports squad/availability capture times, excluded players and reasons, historical scope and coverage gaps. The card exposes this in “Squad and availability checks” and states the forecast date. On the 1 November 2026 refresh, FotMob still lists Emiliano Martínez as injured: Penders can therefore be Chelsea's available goalkeeper. The selector does not hardcode a preferred goalkeeper by name.

Run `.venv\Scripts\python.exe -m src.models.player_selection` to reproduce training and evaluation from local tables. The outputs are `models/player_selection.joblib` and `models/player_selection_report.json`. Startup loads these weights and reconstructs history from the latest local FotMob tables; ingestion does not silently retrain them. Reload the backend after refreshing tables or replacing weights.

The API exposes `starting_probability_pct` and `appearance_probability_pct`. Expected minutes, contribution and goal involvement include nonappearance. A predicted XI is returned even without a performance link; missing performance values are null. Cards show both selection probabilities and explain unavailable estimates.

Historical candidate pools can miss debutants, and transfers outside the covered league are only reflected through subsequent absences and pool expiry when no dated roster exists. Live new arrivals can have uncertain selection probabilities even though they are correctly included in the current roster. No historical injury data is reconstructed. Selection forecasts apply at both horizon labels and must not be read as official confirmed lineups. Old historical fixtures can predate the fitted weights; those interactive predictions are not out-of-sample evaluation evidence.

The expected-XI diagram uses detailed FotMob formation positions (CB, RB, LB, DM, AM, wingers and striker), rather than spreading broad role groups in selection-probability order. `src/models/lineup_layout.py` maximizes summed starting probabilities within compatible recorded positions in the club's latest feasible complete formation (trying the five most recent), using only earlier dates and at most 200 days of history. This can select a lower-probability winger instead of a surplus striker. Individual probabilities and projections keep their evaluated weights. Source coordinates preserve central versus wide positions; the away side is rotated. The formation and its source date are displayed. This is an illustrative recent shape, not a trained formation forecast. If the whole eligible squad cannot fill a recent shape with recorded compatible roles, broad-role selection remains available as a player list without an invented pitch. Same-day and future lineups never supply layout evidence; current-match actual lineups remain in the separate historical match centre. `python -m scripts.evaluate_lineup_layout` compares constrained XI recall with the previous broad-role selector on 2024/25 and 2025/26, saving `models/player_layout_report.json`; the original selection model report still describes its original selector.

The production match score model and frozen prospective match-evaluation protocol are unchanged.

For live predictions, fresh dated squad-listed positions can also fill a compatible slot when a player has no recent league start there (for example, FotMob lists Havertz at ST/CAM/CM/RW). The same seven-day, already-known roster evidence used for eligibility supplies these capabilities; unavailable players remain excluded. Historical evaluation does not backfill today's listed positions.

The separate formation-selector comparison (`models/player_layout_report.json`) found similar XI recall: 2024/25, 79.87% broad-role versus 79.75% constrained; frozen 2025/26, 80.11% versus 80.16% (paired difference 95% CI −0.17 to +0.26 percentage points). All 757 nonempty team-match pools in each season filled a compatible formation. Three empty promoted-team pools per season remain in the coverage-adjusted totals. This supports coherent position constraints without an accuracy-improvement claim; per-player probability metrics are unchanged.
