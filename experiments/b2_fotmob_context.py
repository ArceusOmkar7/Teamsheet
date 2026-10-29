"""FotMob context features for b2-20: fixture congestion across all competitions, manager tenure and an
expected-XI player rating.

Inputs: the FotMob cache and tables (data/raw/fotmob/: match pages' team form lists, fotmob_matches.csv,
        fotmob_lineups.csv, fotmob_match_crosswalk.csv), frozen once by
        python -m experiments.b2_fotmob_context --build into data/phase_b/b2/fotmob_context.csv (harness
        match ids 2016/17-2025/26), which the harness hashes; live refreshes cannot change it.
Outputs: congestion_covariate, manager_covariate, xi_rating_covariate(history) -> home-minus-away columns.
Decisions (all fixed before any score; nothing is tuned):
  - Schedule: each league match page lists both clubs' previous 5 matches in any competition. Their union is
    the club's fixture list. On 29 Oct 2026 every listed match was dated before its page's kickoff, league
    entries matched the league dates exactly, and the list recovered 741-757 of 760 league team-matches a
    season from 2016/17 (63-87% before), so features start in 2016/17 (warm-up; models train from 2017/18).
    A match absent from the league data is a cup or European match (the lists carry no competition name).
  - Congestion: days since the club's previous match in any competition, capped at 14; and non-league matches
    in the 14 days before kickoff. Only matches dated before the kickoff day count.
  - Manager: the coach FotMob lists on the line-up, which is known before kickoff, keyed by FotMob coach id
    (names vary in spelling). Tenure = earlier league matches in the coach's current spell at the club
    (counted from 2010/11, the first FotMob season; a missing coach is treated as the previous coach
    continuing; a previous coach listed again within 3 league matches resumes the spell, so one-match
    stand-ins do not reset it); new_coach = tenure below 5.
  - Expected XI: the starters of the club's previous league match (FotMob's own pre-match default). Each
    player's prior is the mean of the player's last 10 rated league appearances before the kickoff day (any club);
    the team value is the mean over the XI. A player with no rated appearance takes the mean of all ratings
    before that season; a club whose previous league match is over 120 days old (promoted, or the season's
    first match) takes the mean team value of the season before.
  - FotMob values come from outside the harness history, so the leak probe cannot overwrite them;
    tests/test_b2_fotmob_context.py checks the builders use only earlier matches.
Run: python -m experiments.b2_fotmob_context --build   (refuses to overwrite the frozen extract)
"""

import gzip
import json
import sys
import unicodedata
from collections import defaultdict, deque

import numpy as np
import pandas as pd

from src.data_collection.fotmob_fetcher import RAW_FOTMOB_DIR
from src.data_collection.historical_backfill import OUT_DIR, team_id

CONTEXT_PATH = OUT_DIR / "b2" / "fotmob_context.csv"
FIRST_SEASON, LAST_SEASON = "2016-2017", "2025-2026"
REST_CAP, WINDOW_DAYS, NEW_COACH, RATING_WINDOW, STALE_DAYS, RETURN_WITHIN = 14, 14, 5, 10, 120, 3
_context = None  # depends only on the frozen extract, never on harness outcomes


def schedule(matches: pd.DataFrame, pages) -> pd.DataFrame:
    """One row per (club, match) from the league pages' form lists plus the league matches themselves.
    pages: iterable of (fotmob match id, [home form list, away form list])."""
    league = set(matches.match_id.astype(str))
    sides = {str(r.match_id): (r.home_team_id, r.away_team_id) for r in matches.itertuples()}
    rows = {(t, str(r.match_id)): (r.kickoff_utc[:10], True)
            for r in matches.itertuples() for t in (r.home_team_id, r.away_team_id)}
    for match_id, form in pages:
        for team, entries in zip(sides[str(match_id)], form):
            for e in entries:
                fid = e["linkToMatch"].split("#")[-1]
                rows.setdefault((team, fid), (e["date"]["utcTime"][:10], fid in league))
    return pd.DataFrame([(t, f, d, lg) for (t, f), (d, lg) in rows.items()], columns=["team", "fid", "date", "league"])


def congestion(matches: pd.DataFrame, sched: pd.DataFrame) -> pd.DataFrame:
    """Rest days (capped) and non-league matches in the previous WINDOW_DAYS, per league match and side."""
    by_team = {t: g.sort_values("date") for t, g in sched.assign(date=pd.to_datetime(sched.date)).groupby("team")}
    out = []
    for r in matches.itertuples():
        day = pd.Timestamp(r.kickoff_utc[:10])
        row = {"match_id": r.match_id}
        for side, team in (("home", r.home_team_id), ("away", r.away_team_id)):
            g = by_team[team]
            before = g[g.date < day]
            rest = (day - before.date.iloc[-1]).days if len(before) else REST_CAP
            recent = before[before.date >= day - pd.Timedelta(days=WINDOW_DAYS)]
            row[f"{side}_rest_days"] = min(rest, REST_CAP)
            row[f"{side}_nonleague_14d"] = int((~recent.league).sum())
        out.append(row)
    return pd.DataFrame(out)


def coach_keys(matches: pd.DataFrame) -> pd.DataFrame:
    """A stable key per listed coach: FotMob's coach id; a name-only row takes the id seen with the same
    accent-stripped name elsewhere, else that name (FotMob spells coaches several ways, e.g. Jose/José Mourinho,
    Pep/Josep Guardiola, so names alone create false changes)."""
    out = matches.copy()
    names, ids = [], {}
    for side in ("home", "away"):
        norm = out[f"{side}_coach"].map(_normalise)
        names.append(norm)
        for n, i in zip(norm, out[f"{side}_coach_id"]):
            if isinstance(n, str) and pd.notna(i):
                ids.setdefault(n, int(i))
    for side, norm in zip(("home", "away"), names):
        out[f"{side}_coach_key"] = [f"id:{int(i)}" if pd.notna(i) else (f"id:{ids[n]}" if n in ids else (f"name:{n}" if isinstance(n, str) else None))
                                    for n, i in zip(norm, out[f"{side}_coach_id"])]
    return out


def _normalise(name):
    if not isinstance(name, str):
        return None
    return "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c)).lower().strip()


def manager_tenure(matches: pd.DataFrame) -> pd.DataFrame:
    """Earlier league matches in the listed coach's current spell at the club. A spell survives a stand-in:
    if the previous coach is listed again within RETURN_WITHIN league matches, the count resumes (the stand-in's
    matches are not counted). Decided from earlier matches only."""
    keyed = coach_keys(matches)
    state = {}  # team -> {"coach", "count", "away": matches since the previous coach was last listed, "prev", "prev_count"}
    out = []
    for r in keyed.sort_values("kickoff_utc").itertuples():
        row = {"match_id": r.match_id}
        for side in ("home", "away"):
            team, coach = getattr(r, f"{side}_team_id"), getattr(r, f"{side}_coach_key")
            st = state.setdefault(team, {"coach": None, "count": 0, "prev": None, "prev_count": 0, "away": 0})
            if coach is not None and coach != st["coach"]:
                if coach == st["prev"] and st["away"] < RETURN_WITHIN:
                    st.update(coach=coach, count=st["prev_count"], prev=None, away=0)
                else:
                    st.update(prev=st["coach"], prev_count=st["count"], away=0, coach=coach, count=0)
            row[f"{side}_tenure"] = st["count"]
            st["count"] += 1
            st["away"] += 1
        out.append(row)
    return pd.DataFrame(out)


def xi_rating(matches: pd.DataFrame, lineups: pd.DataFrame) -> pd.DataFrame:
    """Mean prior FotMob rating of the XI that started the club's previous league match."""
    kick = dict(zip(matches.match_id, matches.kickoff_utc.str[:10]))
    lineups = lineups[lineups.match_id.isin(kick)]  # only the matches being built (no later season)
    rated = lineups[lineups.role.isin(["starter", "sub"]) & lineups.rating.notna() & lineups.person_id.notna()]
    starters = lineups[lineups.role.eq("starter") & lineups.person_id.notna()]
    xi = {(m, t): g.person_id.astype(int).tolist() for (m, t), g in starters.groupby(["match_id", "team_id"])}
    ratings_by_day = defaultdict(list)  # day -> [(person, rating)], added to history after the day ends
    for r in rated.itertuples():
        ratings_by_day[kick[r.match_id]].append((int(r.person_id), r.rating))
    history = defaultdict(lambda: deque(maxlen=RATING_WINDOW))
    season_mean, season_team_mean, all_ratings, team_values = {}, {}, [], defaultdict(list)
    last_match = {}  # team -> (match_id, day)
    out = []
    for day, games in matches.assign(day=matches.kickoff_utc.str[:10]).sort_values("kickoff_utc").groupby("day", sort=True):
        for r in games.itertuples():
            season = r.season
            if season not in season_mean:  # frozen at the season's first match day: only earlier ratings
                season_mean[season] = float(np.mean(all_ratings)) if all_ratings else np.nan
                # team_values holds only earlier seasons here, so max() is the season before
                season_team_mean[season] = float(np.mean(team_values[max(team_values)])) if team_values else np.nan
            row = {"match_id": r.match_id}
            for side in ("home", "away"):
                team = getattr(r, f"{side}_team_id")
                previous = last_match.get(team)
                if previous is None or (pd.Timestamp(day) - pd.Timestamp(previous[1])).days > STALE_DAYS:
                    value = season_team_mean[season]
                else:
                    players = xi.get((previous[0], team), [])
                    priors = [np.mean(history[p]) if history[p] else season_mean[season] for p in players]
                    value = float(np.mean(priors)) if priors else season_team_mean[season]
                row[f"{side}_xi_rating"] = value
                if np.isfinite(value):
                    team_values[season].append(value)
            out.append(row)
        for r in games.itertuples():
            for team in (r.home_team_id, r.away_team_id):
                last_match[team] = (r.match_id, day)
        for person, rating in ratings_by_day.get(day, []):
            history[person].append(rating)
            all_ratings.append(rating)
    return pd.DataFrame(out)


def harness_ids(matches: pd.DataFrame) -> pd.Series:
    crosswalk = pd.read_csv(RAW_FOTMOB_DIR / "fotmob_match_crosswalk.csv").set_index("fotmob_match_id")
    cw = crosswalk.loc[matches.match_id]
    return pd.Series((matches.season.astype(str).to_numpy() + "_" + cw.fd_home_team.map(team_id).to_numpy()
                      + "_VS_" + cw.fd_away_team.map(team_id).to_numpy()), index=matches.match_id)


def build() -> pd.DataFrame:
    matches = pd.read_csv(RAW_FOTMOB_DIR / "fotmob_matches.csv")
    matches = matches[matches.season <= int(LAST_SEASON[:4])]

    def pages():
        for match_id in matches.match_id:
            with gzip.open(RAW_FOTMOB_DIR / "matches" / f"{match_id}.json.gz", "rt", encoding="utf-8") as fh:
                yield match_id, json.load(fh)["content"]["matchFacts"].get("teamForm") or [[], []]

    sched = schedule(matches, pages())
    lineups = pd.read_csv(RAW_FOTMOB_DIR / "fotmob_lineups.csv", low_memory=False)
    features = (congestion(matches, sched).merge(manager_tenure(matches), on="match_id")
                .merge(xi_rating(matches, lineups), on="match_id"))
    features["match_id"] = features.match_id.map(harness_ids(matches))
    keep = matches.season >= int(FIRST_SEASON[:4])
    return features[features.match_id.isin(harness_ids(matches)[keep.to_numpy()])].set_index("match_id")


def context() -> pd.DataFrame:
    global _context
    if _context is None:
        _context = pd.read_csv(CONTEXT_PATH, index_col="match_id")
    return _context


def _diff(columns):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        part = history[history.season >= FIRST_SEASON]
        c = context().reindex(part.match_id)
        return pd.DataFrame({f"{name}_diff": fn(c, "home") - fn(c, "away") for name, fn in columns.items()}, index=c.index)
    return covariate


congestion_covariate = _diff({"rest": lambda c, s: c[f"{s}_rest_days"], "nonleague_14d": lambda c, s: c[f"{s}_nonleague_14d"]})
manager_covariate = _diff({"log_tenure": lambda c, s: np.log1p(c[f"{s}_tenure"]),
                           "new_coach": lambda c, s: (c[f"{s}_tenure"] < NEW_COACH).astype(float)})
xi_rating_covariate = _diff({"xi_rating": lambda c, s: c[f"{s}_xi_rating"]})


if __name__ == "__main__":
    if "--build" not in sys.argv:
        sys.exit(__doc__)
    if CONTEXT_PATH.exists():
        sys.exit(f"{CONTEXT_PATH} exists and is frozen for b2-20. Delete it only to start a new experiment.")
    out = build()
    CONTEXT_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(CONTEXT_PATH)
    print(f"{len(out)} matches -> {CONTEXT_PATH}; missing: {out.isna().sum().to_dict()}")
