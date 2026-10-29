# FotMob source assessment (29 October 2026)

Every number below comes from pages fetched on 29 October 2026. The coverage
counts come from the full fetch of every finished EPL match from 2010/11 on
(see Pilot). The field-level details come from sampled pages and are marked as
samples where that matters.

## Terms and access

- [`robots.txt`](https://www.fotmob.com/robots.txt): `User-agent: *` gets
  `Allow: /` and `Disallow: /api/*` (plus `/auth/*`, `/info`, `/health`,
  `/contact_us`). Only Googlebot, Qwantbot, Bingbot and AmazonAdBot may use `/api/*`.
- [Terms of Use](https://www.fotmob.com/tos.txt), dated 22 October 2026,
  *Data usage & scraping*: scraping or reproduction without express written
  consent is prohibited, and "the use of automatic services (robots, spiders,
  etc.), as well as other methods for systematic, regular, or bulk retrieval
  of data, is forbidden". robots.txt does not grant scraping rights.
- User decision (29 Oct, projectmem): scrape anyway for educational use, with the
  user accepting responsibility (same basis as Transfermarkt). Constraints: public
  page data only, never `/api/*`, cached raw files in gitignored `data/raw/fotmob/`,
  and an isolated pilot before any merge. The user also required a full fetch in
  under 30 minutes, so the rate limit is 8 parallel workers rather than a
  per-request delay (decision logged 29 Oct).
- `data.fotmob.com` (season stat JSON linked from league pages) is a private
  S3 bucket: `robots.txt` returns 403. `pub.fotmob.com` (player match history,
  older fixtures) has `Disallow: /`. Neither is needed.

## How the pages work

- Page HTML embeds the full payload as Next.js `__NEXT_DATA__`
  (`props.pageProps`). A plain HTTP GET with a browser User-Agent works; no
  browser or bot challenge was needed.
- Season fixtures with match ids:
  `/leagues/47/fixtures/premier-league?season=2010%2F2011` →
  `pageProps.fixtures.allMatches` (id, round, home/away ids, UTC kickoff, score).
- **One match:** `/match/{matchId}`. The link form `/matches/{slug}/{code}#{id}`
  does not identify a match on the server. The `#id` fragment is never sent,
  and the server renders the latest meeting of that team pair. For example,
  `#840061` (WBA v Man Utd, 1 Jan 2011) rendered the 14 Feb 2021 game instead.

## Coverage by season

Counts of `coverageLevel` come from the full fetch of every finished match
(29 Oct). The field descriptions come from one sampled match per tier.

| Seasons | `coverageLevel` counts | What a match at that level has |
|---|---|---|
| 2010/11 | 269 `lower` (111 missing) | Lineups, coaches, attendance, referee, 4 team stats |
| 2011/12 – 2015/16 | 375–379 `lower`, 1–5 `ratings` | Same |
| 2016/17 – 2019/20 | 319–380 `ratings` (2017/18: 61 `lower`; 2018/19–2019/20: 1–4 `xG`) | Plus player ratings, 31 team stats and per-player stats (~13.7k rows a season); no shots or xG |
| 2020/21 – 2025/26 | all `xG` | Plus shotmap (per-shot xG, xGOT, location, situation), xG split open/set/non-penalty, 37 stats, per-player stats; momentum from 2022/23 |
| 2025/26 – 2026/27 | all `xG` | Plus physical metrics (distance, running, sprints) and weather |

- **Missing:** 111 of 380 2010/11 matches (12 Jan to 22 May 2011) return 404 on
  both the page and the data route. They're listed in
  `data/raw/fotmob/fotmob_missing.csv`.
- **The 381st match in 2023/24** is Bournemouth v Luton on 16 Dec 2023,
  abandoned at 1-1 and replayed on 13 Mar 2024. FotMob marks it `finished` and
  `cancelled`, and the fetcher skips cancelled fixtures.
- **Coaches** are missing on 170 2011/12 matches (13 Aug 2011 to 4 Mar 2012) and
  on 1 match in 2010/11. Every other season is complete.
- **Check against Football-Data:** all 6,049 parsed matches join the E0 season
  files on date plus home and away team, with 0 score mismatches. Join on
  FotMob team id, because its team names change across seasons
  ("Wolverhampton" in 2011/12).
- Player market values appear on line-ups only in some sampled seasons
  (2022/23, 2024/25+).
- Match pages' `teamForm` includes cup and European games, for example Young
  Boys before Man Utd on 3 Jan 2022.

## Injuries and line-ups: forward collection only

- **Upcoming** match pages list unavailable players per side, each with a type
  (`injury`, `suspension`, `internationalDuty`) and an `expectedReturn` (for
  example, "Mid November 2026" for Liverpool v Arsenal, 1 Nov). The pre-match
  line-up is `lineupType: lastStarting11`, the previous XI, not a predicted XI.
- **Historical** unavailable lists are not usable as pre-match data:
  - Match 3055933 (Newcastle v Everton, 28 Dec 2019): every entry's
    `lastUpdated` is 29–30 Dec 2019, after kickoff.
  - Match 3610137 (Man Utd v Wolves, 3 Jan 2022) lists players who joined those
    clubs later (Mainoo, de Ligt, Lisandro Martinez) with return dates in
    2025–26. It is a later list attached to an old match.
- The only leak-safe use is to snapshot upcoming match pages ourselves before
  kickoff and store our own fetch timestamp. Model use waits until enough
  seasons have accumulated.

## Player pages

`/players/{id}/{slug}` → `pageProps.data` (sampled: Haaland, 737066).

- Bio: date of birth, height, preferred foot, nationality, shirt, contract end,
  positions with occurrence counts, and current injury or international duty.
- Career history: dated club spells (senior, youth, national team) and per-season
  appearances, goals, assists and rating per competition (Haaland: back to 2016).
- Market-value series: 71 dated points (2017-01 to 2026-10), each with lower and
  upper bounds and the club at the time. The source is SciSports, not Transfermarkt.
- The last ~68 matches with minutes, goals, assists, cards and rating, plus the
  next match.
- **Current season only:** stats in six groups (shooting incl. xG, xGOT, xA;
  passing; possession; defending; physical, i.e. distance, sprints and top
  speed; discipline), each with a per-90 value and a percentile, plus that
  season's shotmap and heatmap.
- Past-season deep stats are not in the page HTML: `?season=` variants returned
  the current season. They load from `pub.fotmob.com`, whose robots.txt is
  `Disallow: /`. The way to get them is to rebuild from `/match/{id}`
  `playerStats`, which has per-player rows from 2016/17 (about 13.7k a season)
  and minutes on every starter from 2020/21. The single 2016/17 match first
  sampled had empty stat lists, but the full fetch shows that match was not typical.
- **Crosswalk:** match `playerStats` carry `optaId`, which equals the FPL
  bootstrap `code`. All 40 players in match 5795486 (24 Oct 2026) matched
  `data/raw/availability/fpl_bootstrap_raw.json` exactly.

## Team and coach pages

`/teams/{id}/overview/{slug}` → `pageProps.fallback["team-{id}"]` (sampled: Man City, 8456).

- Squad grouped by role, with age, height, nationality, current injury and
  expected return, transfer value, and season goals, assists, cards and rating.
- Transfers and rumours for the current window only (Man City: 58 transfers since
  2026-01-06; rumours carry a source and a probability).
- All-competition fixtures (Premier League, Champions League, EFL Cup, Community
  Shield, friendlies), league rank per season back to 2010/11, venue capacity,
  surface and opening year, and trophies.
- `coachHistory`: one row per season with W/D/L from 2012/13. It cannot show a
  mid-season change, and 2010/11 and 2011/12 are missing.
- **The coach is on every match line-up back to 2010/11**: match 840061 on
  1 Jan 2011 lists Di Matteo and Ferguson. This is the leak-safe source for
  manager tenure and new-manager effects.
- Coach pages (`/players/{id}`, `isCoach: true`, e.g. Guardiola 41636): dated
  spells per club with all-competition matches and W/D/L, plus coach trophies.
  Those totals are as of today, so as-of features must come from per-match data.

## What it could add to the project

Written before the pilot; the outcome of each item is in "Pilot" below.

- Attendance: currently 0 populated rows.
- European and cup fixtures for congestion and rest: b2-11 recorded "European
  midweek untestable (no source)".
- A second xG provider, plus xGOT, from 2020/21. Understat
  already covers xG, so this is only worth testing as an addition.
- Forward injury and suspension snapshots: the project has no injury data today.
- Manager per match from 2010/11: tenure, a new-manager flag, and the manager's
  record so far. None of these is in the project yet.
- Per-player match stats from 2020/21, linked to FPL by Opta id: an independent
  second player source next to Understat.
- Dated SciSports player values, a second valuation series beside the
  Transfermarkt values used in b2-04.

## Pilot

1. **Done:** `src/data_collection/fotmob_fetcher.py` (tests in
   `tests/test_fotmob_fetcher.py`). It reads the Next.js page-data route
   `/_next/data/{buildId}/{route}.json`, which carries the same JSON the page
   embeds: 36 KB gzipped against 1.2 MB of HTML per match. robots.txt only
   blocks `/api/*`. It runs 8 parallel workers, and a cache lets it resume.
   - The full fetch for 2010/11 to 2026/27 took **15 min 7 s** for 6,161
     match pages, with one HTTP 500 retried and no 429 or 403.
   - A cached re-run takes 46 s. The raw cache is 290 MB.
   - Output: `fotmob_matches.csv`, one row per match with teams, score,
     coverage level and both coaches.
   - `--players` fetched 3,822 player and coach pages (everyone in a 2010/11+
     line-up) in 13 min 45 s. 12 have no FotMob profile and are listed as
     missing. The cache is 191 MB.
2. **Done:** `src/data_collection/fotmob_tables.py` (tests in
   `tests/test_fotmob_tables.py`) parses the cache in about a minute into
   `data/raw/fotmob/`:

   | Table | Rows |
   |---|---|
   | `fotmob_lineups.csv` (starters, subs, coaches, sub minutes, ratings, pitch layout) | 238,631 |
   | `fotmob_events.csv` (goals and cards; event goals equal the score in 6,049 of 6,049 matches) | 38,895 |
   | `fotmob_player_match_stats.csv` (83 columns) | 151,114 |
   | `fotmob_shots.csv` | 60,951 |
   | `fotmob_team_match_stats.csv` | 318,476 |
   | `fotmob_people.csv` | 3,810 |
   | `fotmob_market_values.csv` (SciSports) | 156,781 |
   | `fotmob_career.csv` | 45,313 |
   | `fotmob_match_crosswalk.csv` | 6,049 |
   | `fotmob_player_crosswalk.csv` | 2,803 |
   | `fotmob_teams.csv` (FotMob team id to our club code, all 42) | 42 |

   Checks on 29 Oct:
   - All 6,049 matches join Football-Data, and all 2,360 processed matches
     (2020/21+) join our `match_id` one-to-one.
   - Every team-match has 11 starters.
   - Shot goals equal the score in **2,365 of 2,365** xG-era matches. An own
     goal's `teamId` is the scorer's own team, so it is credited to the
     opponent.
   - Team-match xG correlates 0.937 with Understat (n = 4,720; mean 1.441 vs 1.518).
   - 5,877 of 6,049 matches have both coaches.
   - The player crosswalk links 583 FotMob people to FPL and Understat through
     `player_crosswalk.csv`, which holds current FPL players only. That covers
     3,075 of 3,200 2026/27 player-match rows.

   Data quirks:
   - Person id 0 is FotMob's unknown-player placeholder and is excluded.
   - Kesler-Hayden has two Opta ids and is left unlinked.
   - Alex Matos has two FotMob ids.
   - About 1% of career dates are epoch milliseconds.
   - 463 early coaches have a name but no id.
3. **Done:** the full per-season coverage count (above).
4. **Done:** `python -m src.data_collection.fotmob_fetcher --snapshot [days_ahead]`
   saves upcoming, not-yet-started match pages with our own fetch time
   (`snapshots/{match_id}/{fetched_at}.json.gz`). It also appends their
   unavailable players to `fotmob_unavailable_snapshots.csv`. The first run
   (29 Oct, 3 days ahead) covered 8 matches and 72 players: 69 injured,
   3 suspended. It has to run daily to cover every match, and it is not yet
   scheduled.
5. **Done (model):** pre-registered experiments b2-17 to b2-20 (`docs/phase_b2_findings.md`). FotMob
   team xG and xGOT ratings, combinations and committees of them, all-competition fixture congestion,
   manager tenure and an expected-XI FotMob rating add nothing measurable to the production score
   model. Frozen inputs: `data/phase_b/b2/fotmob_xg.csv`, `fotmob_npxg.csv`, `fotmob_context.csv`.
   Two findings from that work: FotMob's team xG is below the sum of its shots' xG in about 19% of
   matches (it does not publish why), and coach names vary in spelling, so coaches are keyed by
   FotMob coach id.
6. **Done (explorer):** the Match centre, Shot map and Profiles tabs (`src/api/fotmob.py`,
   `frontend/src/components/explorer/fotmob/`). Match xG there is FotMob's own team figure; shot
   totals are labelled as sums of shot xG; own goals are not drawn as shots.
7. **Open:** schedule the daily snapshot (user approval needed), for example
   `schtasks /Create /TN "football_pred FotMob snapshot" /SC DAILY /ST 09:00 /TR "cmd /c cd /d C:\Users\hp\Documents\Projects\football_pred && .venv\Scripts\python -m src.data_collection.fotmob_fetcher --snapshot 3"`.
