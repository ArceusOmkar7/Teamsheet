# FotMob source assessment (29 October 2026)

Exploration only. No ingestion code and no FotMob data in `data/`. Every
number below comes from pages fetched on 29 October 2026, which were mostly
**one sampled finished match per season**. Per-season coverage rates are
therefore unverified until a full pilot counts them.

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
  page HTML only, never `/api/*`, slow rate, cached raw files in gitignored
  `data/raw/fotmob/`, and an isolated pilot before any merge.
- `data.fotmob.com` (season stat JSON linked from league pages) is a private
  S3 bucket: `robots.txt` returns 403. Not needed.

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

## Coverage by season (one sampled match each)

| Seasons | `coverageLevel` | What the sampled match had |
|---|---|---|
| 2010/11, 2012/13, 2014/15 | `lower` | Lineups, attendance, referee (missing in 2012/13), 4 team stats |
| 2016/17 – 2019/20 | `ratings` | Plus player ratings, 31 team stats, per-player stats; no shots or xG |
| 2020/21 – 2024/25 | `xG` | Plus shotmap (per-shot xG, xGOT, location, situation), xG split open/set/non-penalty, 37 stats; momentum from 2022/23 |
| 2025/26 – 2026/27 | `xG` | Plus physical metrics (distance, running, sprints) and weather |

Fixture lists show 380 matches per season, except 2023/24, which shows 381.
That extra match is unexplained and needs a check before any merge. Player
market values appear on lineups only in some sampled seasons (2022/23,
2024/25+). Match pages' `teamForm` includes cup and European games, for example
Young Boys before Man Utd on 3 Jan 2022.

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

## What it could add to the project

- Attendance: currently 0 populated rows.
- European and cup fixtures for congestion and rest: b2-11 recorded "European
  midweek untestable (no source)".
- A second xG provider, plus xGOT, from 2020/21. Understat
  already covers xG, so this is only worth testing as an addition.
- Forward injury and suspension snapshots: the project has no injury data today.

## Suggested pilot (not started)

1. A fetcher that caches `/match/{id}` and season fixture pages under
   `data/raw/fotmob/` with a delay between requests and resume support.
2. A crosswalk from FotMob team and match ids to our matches, by date and teams,
   with every unmatched row reported.
3. A full per-season coverage count to replace the samples above.
4. A daily pre-kickoff snapshot of upcoming match pages for injuries.
5. Any feature test is pre-registered under the b2 harness. The frozen live
   protocol stays untouched.
