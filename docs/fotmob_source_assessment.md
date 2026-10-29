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
| 2016/17 – 2019/20 | 319–380 `ratings` (2017/18: 61 `lower`; 2018/19–2019/20: 1–4 `xG`) | Plus player ratings and 31 team stats; no shots or xG |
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
  `playerStats`, which is complete per player from 2020/21. In the 2016/17
  sample, those entries had empty stat lists, so only line-up ratings exist there.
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
   - Player and coach pages run with `--players`; that hasn't been run yet.
2. **Next:** a crosswalk from FotMob match ids to our matches. The date-plus-team
   join above already works. Players link to FPL by Opta id. Every unmatched
   row gets reported.
3. **Done:** the full per-season coverage count (above).
4. **Next:** a daily pre-kickoff snapshot of upcoming match pages for injuries.
5. Any feature test is pre-registered under the b2 harness. The frozen live
   protocol stays untouched.
