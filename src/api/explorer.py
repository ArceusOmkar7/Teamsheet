"""Read-only explorer over verified local archives; no model or ledger mutations.
Inputs: local result, match-statistic, odds, player and Transfermarkt CSVs. Outputs: filtered rows, aggregates, CSV.
Decisions: match statistics and odds come from the Football-Data season files (production copy wins over the
Phase B copy); market probabilities are Bet365 pre-closing odds with the margin removed proportionally; the
Football-Data market average and Bet365 closing odds exist from 2019/20 only (the older Betbrain average is a
different provider and is not relabelled); squad value is the latest Transfermarkt valuation strictly before a
club's first match of the season. Missing values stay missing.
Run: uvicorn src.api.main:app
"""
from functools import lru_cache
import io
import json
import pandas as pd
import numpy as np
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from src.utils.config import PROCESSED_DIR, RAW_STATS_DIR
from src.preprocessing.entity_resolver import FULL_TEAM_NAMES
from src.data_collection.historical_backfill import HISTORICAL_ALIASES, team_id
TEAM_LABELS = {**{code: name for name, code in HISTORICAL_ALIASES.items()}, **FULL_TEAM_NAMES}

router = APIRouter(prefix="/explorer", tags=["explorer"])
ROOT = PROCESSED_DIR.parent.parent
FILES = [PROCESSED_DIR / "matches.csv", ROOT / "data/phase_b/history.csv", PROCESSED_DIR / "player_features.csv", RAW_STATS_DIR / "understat_player_match_logs_raw.csv", ROOT / "data/raw/availability/fpl_bootstrap_raw.json", PROCESSED_DIR / "player_crosswalk.csv"]
E0_DIRS = [ROOT / "data/phase_b/raw", ROOT / "data/raw/football_data"]  # later directory wins, as in historical_backfill
TM_FILES = [ROOT / "data/raw/transfermarkt" / f for f in ["tm_club_seasons.csv", "tm_squads.csv", "tm_market_values.csv", "tm_transfers.csv"]]
MATCH_STATS = {"HTHG": "home_ht_goals", "HTAG": "away_ht_goals", "Referee": "referee", "HS": "home_shots", "AS": "away_shots", "HST": "home_shots_on_target", "AST": "away_shots_on_target", "HC": "home_corners", "AC": "away_corners", "HF": "home_fouls", "AF": "away_fouls", "HY": "home_yellow_cards", "AY": "away_yellow_cards", "HR": "home_red_cards", "AR": "away_red_cards",
               "B365H": "b365_home", "B365D": "b365_draw", "B365A": "b365_away", "B365CH": "b365_close_home", "B365CD": "b365_close_draw", "B365CA": "b365_close_away", "AvgH": "avg_home", "AvgD": "avg_draw", "AvgA": "avg_away", "AvgCH": "avg_close_home", "AvgCD": "avg_close_draw", "AvgCA": "avg_close_away", "PSCH": "pinnacle_close_home", "PSCD": "pinnacle_close_draw", "PSCA": "pinnacle_close_away", "Avg>2.5": "avg_over_2_5", "Avg<2.5": "avg_under_2_5"}
# Team view: (team statistic, home column, away column).
TEAM_STATS = [("shots", "home_shots", "away_shots"), ("shots_on_target", "home_shots_on_target", "away_shots_on_target"), ("corners", "home_corners", "away_corners"), ("fouls", "home_fouls", "away_fouls"), ("yellow_cards", "home_yellow_cards", "away_yellow_cards"), ("red_cards", "home_red_cards", "away_red_cards")]
TEAM_METRICS = ["points", "wins", "draws", "losses", "goals", "conceded", "xg", "xga", "clean_sheets", "market_points", "shots", "shots_on_target", "corners", "fouls", "yellow_cards", "red_cards"]
PLAYER_METRICS = ["goals", "assists", "xg", "xa", "shots", "key_passes", "xg_chain", "xg_buildup", "own_goals", "yellow_cards", "red_cards"]


def e0_files():
    files = {}
    for folder in E0_DIRS:
        files.update({p.name: p for p in folder.glob("E0_*.csv")})
    return [files[name] for name in sorted(files)]


def signature():
    return tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in [*FILES, *e0_files(), *TM_FILES] if p.exists())


def match_statistics():
    frames = []
    for path in e0_files():
        code = path.stem.split("_")[1]
        raw = pd.read_csv(path, encoding="utf-8-sig").dropna(subset=["HomeTeam", "AwayTeam"])
        out = pd.DataFrame({"match_id": f"20{code[:2]}_" + raw.HomeTeam.map(team_id) + "_VS_" + raw.AwayTeam.map(team_id)})
        for source, name in MATCH_STATS.items():
            out[name] = raw[source] if source in raw else np.nan
        frames.append(out)
    stats = pd.concat(frames, ignore_index=True)
    if stats.match_id.duplicated().any():
        raise HTTPException(503, "Duplicate fixtures across Football-Data season files")
    odds = stats[["b365_home", "b365_draw", "b365_away"]].apply(pd.to_numeric, errors="coerce")
    inverse = 1 / odds.where(odds > 1)
    for side, column in zip(["home", "draw", "away"], inverse):
        stats[f"market_{side}_prob"] = inverse[column] / inverse.sum(axis=1, min_count=3)
    return stats


@lru_cache(maxsize=2)
def load_data(version):
    recent = pd.read_csv(FILES[0])
    history = pd.read_csv(FILES[1]) if FILES[1].exists() else recent.iloc[:0]
    overlap=recent.merge(history, on="match_id", suffixes=("_recent", "_history"))
    for field in ["date", "home_team_id", "away_team_id", "home_goals", "away_goals"]:
        if not overlap[field+"_recent"].eq(overlap[field+"_history"]).all():
            raise HTTPException(503, "Result archives disagree; reconcile source records before exploration")
    matches = pd.concat([recent, history], ignore_index=True).drop_duplicates("match_id", keep="first")
    matches = matches[["match_id", "season", "date", "kickoff_time", "home_team_id", "away_team_id", "home_goals", "away_goals", "home_xg", "away_xg", "weather_temp_c", "weather_rain", "weather_wind_kmh"]].copy()
    matches["result_label"] = np.where(matches.home_goals > matches.away_goals, "H", np.where(matches.home_goals == matches.away_goals, "D", "A"))
    if e0_files():
        matches = matches.merge(match_statistics(), on="match_id", how="left", validate="one_to_one")
        # The de-vigged pre-closing probability the market gave the result that happened.
        matches["result_market_prob"] = matches.market_home_prob.where(matches.result_label.eq("H"), matches.market_draw_prob.where(matches.result_label.eq("D"), matches.market_away_prob))
    features = pd.read_csv(FILES[2], usecols=["player_id", "match_id", "date", "season", "team_id", "minutes_label", "role_group", "is_home", "player_match_id"])
    raw = pd.read_csv(FILES[3])
    raw["player_id"] = "UND_" + raw.player_id.astype(str)
    raw["player_match_id"] = "PM_M_" + raw.game_id.astype(str) + "_" + raw.player_id
    players = features.merge(raw, on=["player_id", "player_match_id"], validate="one_to_one", suffixes=("", "_raw"))
    players["name"] = players["player"]
    players["minutes"] = players.minutes_label
    players["photo"] = None
    players["fpl_price"] = None
    for field in ["fpl_current_club", "fpl_position", "fpl_status", "fpl_news"]:
        players[field] = None
    if FILES[4].exists() and FILES[5].exists():
        bootstrap = json.loads(FILES[4].read_text(encoding="utf-8"))
        fpl = {"FPL_"+str(p["id"]): p for p in bootstrap["elements"]}
        links = pd.read_csv(FILES[5]).dropna(subset=["understat_id"]).drop_duplicates("understat_id")
        profiles = {r.understat_id: fpl.get(r.fpl_id, {}) for r in links.itertuples()}
        players["photo"] = players.player_id.map(lambda k: profiles.get(k, {}).get("photo"))
        players["fpl_price"] = players.player_id.map(lambda k: profiles.get(k, {}).get("now_cost", 0)/10 or None)
        team_names = {t["id"]:t["name"] for t in bootstrap["teams"]}
        positions = {t["id"]:t["singular_name"] for t in bootstrap["element_types"]}
        players["fpl_current_club"] = players.player_id.map(lambda k: team_names.get(profiles.get(k, {}).get("team")))
        players["fpl_position"] = players.player_id.map(lambda k: positions.get(profiles.get(k, {}).get("element_type")))
        players["fpl_status"] = players.player_id.map(lambda k: profiles.get(k, {}).get("status"))
        players["fpl_news"] = players.player_id.map(lambda k: profiles.get(k, {}).get("news") or None)
    return matches, players


@lru_cache(maxsize=2)
def squad_value_table(version):
    """Transfermarkt squad value per (season, club), dated the day of the club's first match that season."""
    if not all(p.exists() for p in TM_FILES):
        return pd.DataFrame(columns=["season", "team_id", "as_of", "value_eur", "n_players", "n_valued"])
    from src.features.squad_value import SquadValues, CODE_TO_TM
    matches, _ = load_data(version)
    sides = [matches[["season", "date", side]].rename(columns={side: "team_id"}) for side in ["home_team_id", "away_team_id"]]
    first = pd.concat(sides).groupby(["season", "team_id"], as_index=False).date.min()
    first = first[first.team_id.isin(CODE_TO_TM)].reset_index(drop=True)
    values = SquadValues(TM_FILES[0].parent).squad_values(first)
    return first.join(values).rename(columns={"date": "as_of"})


def clean(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso"))

@router.get("/options")
def options():
    matches, players = load_data(signature())
    coverage = [{"season": season, "results": len(group), "xg": int(group.home_xg.notna().sum()), "match_stats": int(group.home_shots.notna().sum()), "odds": int(group.b365_home.notna().sum()), "player_appearances": int(players.season.eq(season).sum())} for season, group in matches.groupby("season")]
    return {"seasons": sorted(matches.season.unique(), reverse=True), "teams": sorted(set(matches.home_team_id)|set(matches.away_team_id)), "names": TEAM_LABELS, "roles": sorted(players.role_group.dropna().unique()), "matches": len(matches), "player_rows": len(players), "latest_result": matches.date.max(), "coverage_by_season": coverage, "note": "Player history covers eligible appearances only. xG coverage varies; FPL prices and photos describe the current snapshot."}

@router.get("/query")
def query(mode: str = "teams", season: str = "", team: str = "", search: str = "", role: str = "", start: str = "", end: str = "", venue: str = "", minimum_minutes: int = Query(0, ge=0), per90: bool = False, offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200), export: bool = False, entity: str = "", entities: str = "", detail: bool = False, sort_by: str = "goals"):
    for value in [start, end]:
        if value:
            try:
                from datetime import date
                date.fromisoformat(value)
            except ValueError:
                raise HTTPException(422, "Dates must use YYYY-MM-DD")
    if start and end and start > end:
        raise HTTPException(422, "Start date must precede end date")
    if mode not in {"teams", "players", "matches"}:
        raise HTTPException(422, "Unknown explorer view")
    version = signature()
    matches, players = load_data(version)
    df = (players if mode == "players" else matches).copy()
    for col, value, op in [("season", season, "eq"), ("date", start, "ge"), ("date", end, "le")]:
        if value:
            df = df[getattr(df[col], op)(value)]
    if mode == "players":
        if entity: df = df[df.player_id == entity]
        if entities: df = df[df.player_id.isin(entities.split(",")[:4])]
        if team: df = df[df.team_id == team]
        if role: df = df[df.role_group == role]
        if venue: df = df[df.is_home == (venue == "home")]
        if search: df = df[df.name.str.contains(search, case=False, regex=False)]
        metrics = PLAYER_METRICS
        df["entity"] = df.player_id
        df["label"] = df.name
    elif mode == "teams":
        home = df.assign(entity=df.home_team_id, opponent=df.away_team_id, goals=df.home_goals, conceded=df.away_goals, xg=df.home_xg, xga=df.away_xg, win_prob=df.market_home_prob, side="home")
        away = df.assign(entity=df.away_team_id, opponent=df.home_team_id, goals=df.away_goals, conceded=df.home_goals, xg=df.away_xg, xga=df.home_xg, win_prob=df.market_away_prob, side="away")
        df = pd.concat([home, away], ignore_index=True)
        if entities: df = df[df.entity.isin(entities.split(",")[:4])]
        if team: df = df[df.entity == team]
        if venue: df = df[df.side == venue]
        if search: df = df[(df.entity + " " + df.entity.map(TEAM_LABELS).fillna("")).str.contains(search, case=False, regex=False)]
        df["label"] = df.entity
        df["wins"], df["draws"], df["losses"] = (df.goals > df.conceded)*1, (df.goals == df.conceded)*1, (df.goals < df.conceded)*1
        df["points"] = df.wins*3 + df.draws
        df["result"] = np.where(df.wins.eq(1), "W", np.where(df.draws.eq(1), "D", "L"))
        df["clean_sheets"] = (df.conceded == 0)*1
        # Points the de-vigged pre-closing odds expected: 3 P(win) + P(draw).
        df["market_points"] = 3*df.win_prob + df.market_draw_prob
        for field, hc, ac in TEAM_STATS:
            df[field] = df[hc].where(df.side.eq("home"), df[ac])
        metrics = TEAM_METRICS
    else:
        if team: df = df[(df.home_team_id == team)|(df.away_team_id == team)]
        if venue and team: df = df[df["home_team_id" if venue == "home" else "away_team_id"] == team]
        if search:
            text = df.home_team_id + " " + df.home_team_id.map(TEAM_LABELS).fillna("") + " " + df.away_team_id + " " + df.away_team_id.map(TEAM_LABELS).fillna("") + " " + df.referee.fillna("").astype(str) + " " + df.date.astype(str)
            df = df[text.str.contains(search, case=False, regex=False)]
        df = df.sort_values(["result_market_prob", "date"], ascending=[True, False], na_position="last") if sort_by == "upset" else df.sort_values(["date", "match_id"], ascending=[False, True])
        metrics = ["home_goals", "away_goals", "home_xg", "away_xg", "home_shots", "b365_home"]
    if detail:
        return {"rows": clean(df.sort_values("date", ascending=False)), "source": "Understat" if mode == "players" else "Football-Data / Understat"}
    if mode != "matches":
        grouped = df.groupby("entity", sort=False)
        sums = grouped[metrics].sum(min_count=1)
        sums["appearances" if mode == "players" else "games"] = grouped.size()
        sums["label"] = grouped.label.first()
        if mode == "players":
            sums["minutes"] = grouped.minutes.sum()
            sums["club"] = df.sort_values("date").groupby("entity").team_id.last()
            roles = df.groupby(["entity", "role_group"]).size().reset_index(name="n").sort_values("n", ascending=False, kind="stable")
            sums["role"] = roles.drop_duplicates("entity").set_index("entity").role_group
            sums["photo"] = grouped.photo.first()
            sums["fpl_price"] = grouped.fpl_price.first()
            for field in ["fpl_current_club", "fpl_position", "fpl_status", "fpl_news"]:
                sums[field] = grouped[field].first()
            sums = sums[sums.minutes >= minimum_minutes]
            df = df[df.entity.isin(sums.index)]
            if per90:
                sums[metrics] = sums[metrics].div(sums.minutes.where(sums.minutes > 0), axis=0)*90
        else:
            sums["odds_games"] = grouped.market_points.count()
            sums["points_on_odds_games"] = df[df.market_points.notna()].groupby("entity").points.sum()
            if season:
                values = squad_value_table(version)
                sums["squad_value_eur"] = values[values.season.eq(season)].set_index("team_id").value_eur
        sums["xg_games"] = grouped.xg.count()
        sums["goals_on_xg_games"] = df[df.xg.notna()].groupby("entity").goals.sum()
        if mode == "players" and per90:
            sums["goals_on_xg_games"] = sums.goals_on_xg_games / sums.minutes.where(sums.minutes > 0) * 90
        rows = sums.reset_index().sort_values(sort_by if sort_by in metrics else "goals", ascending=False, kind="stable")
        trends = df.groupby(["date", "entity"], as_index=False)[metrics].sum(min_count=1)
        # Trend values are observed totals, even when ranking rates are per90.
        trend = clean(trends)
    else:
        rows, trend = df, []
    if export:
        out = io.StringIO(); rows.to_csv(out, index=False)
        return StreamingResponse(iter([out.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=teamsheet-explorer.csv"})
    coverage = {c: {"available": int(df[c].notna().sum()), "total": len(df)} for c in metrics}
    return {"total_matched": len(rows), "observations": len(df), "coverage": coverage, "rows": clean(rows.iloc[offset:offset+limit]), "trend": trend, "units": "per90" if mode == "players" and per90 else "totals", "source": "Understat" if mode == "players" else "Football-Data results, statistics and odds / Understat xG", "latest_result": None if df.empty else str(df.date.max())}


@router.get("/squad-values")
def squad_values(team: str):
    values = squad_value_table(signature())
    rows = values[values.team_id.eq(team)].sort_values("season")
    return {"team": team, "rows": clean(rows), "source": "Transfermarkt market values: latest valuation strictly before the club's first match of the season; players never valued add nothing."}


def metric(group, label, unit, definition):
    return {"group": group, "label": label, "unit": unit, "definition": definition}

FORM = "the club's previous five league games in the archive; with fewer than five earlier games the gap is filled with the league average"
ANALYSIS_METRICS = {
    "odds_elo_diff": metric("Strength", "Odds-Elo gap", "rating points", "Home minus away odds-derived Elo before kick-off: the rating behind the production match model, moved toward what Bet365 pre-closing odds implied for each earlier match."),
    "elo_diff": metric("Strength", "Goal-margin Elo gap", "Elo points", "Home minus away Elo from earlier results and goal margins. The production model no longer uses it."),
    "home_team_elo": metric("Strength", "Home goal-margin Elo", "Elo points", "Home club's goal-margin Elo before kick-off."),
    "away_team_elo": metric("Strength", "Away goal-margin Elo", "Elo points", "Away club's goal-margin Elo before kick-off."),
    "implied_home_prob": metric("Market", "Market home-win chance", "probability", "Bet365 pre-closing home-win probability with the bookmaker margin removed proportionally."),
    "implied_draw_prob": metric("Market", "Market draw chance", "probability", "Bet365 pre-closing draw probability with the bookmaker margin removed proportionally."),
    "implied_away_prob": metric("Market", "Market away-win chance", "probability", "Bet365 pre-closing away-win probability with the bookmaker margin removed proportionally."),
    "points_diff_last_5": metric("Recent form", "Points form gap", "points", f"Home minus away points from {FORM}."),
    "home_points_last_5": metric("Recent form", "Home points form", "points", f"Home club's points from {FORM}."),
    "away_points_last_5": metric("Recent form", "Away points form", "points", f"Away club's points from {FORM}."),
    "xg_diff_form_last_5": metric("Recent form", "xG form gap", "xG", f"Home minus away xG difference (xG for minus xG against) over {FORM}."),
    "home_xg_for_last_5": metric("Recent form", "Home xG created", "xG", f"xG the home club created over {FORM}."),
    "home_xg_against_last_5": metric("Recent form", "Home xG conceded", "xG", f"xG the home club conceded over {FORM}."),
    "away_xg_for_last_5": metric("Recent form", "Away xG created", "xG", f"xG the away club created over {FORM}."),
    "away_xg_against_last_5": metric("Recent form", "Away xG conceded", "xG", f"xG the away club conceded over {FORM}."),
    "rest_days_diff": metric("Schedule", "Rest gap", "days", "Home minus away days since each club's previous league match. Rest is capped at 30, so a season opener reads 30."),
    "home_rest_days": metric("Schedule", "Home rest", "days", "Days since the home club's previous league match, capped at 30."),
    "away_rest_days": metric("Schedule", "Away rest", "days", "Days since the away club's previous league match, capped at 30."),
    "home_matches_last_14_days": metric("Schedule", "Home matches in 14 days", "matches", "League matches the home club played in the 14 days before kick-off."),
    "away_matches_last_14_days": metric("Schedule", "Away matches in 14 days", "matches", "League matches the away club played in the 14 days before kick-off."),
}

@lru_cache(maxsize=2)
def analysis_data(version):
    frame = pd.read_csv(PROCESSED_DIR / "match_features.csv")
    try:
        from src.models.score_model import OddsEloBook
        return frame.assign(odds_elo_diff=frame.match_id.map(OddsEloBook().played))
    except FileNotFoundError:
        return frame.assign(odds_elo_diff=np.nan)

@router.get("/analysis")
def analysis(season: str = "", team: str = "", start: str = "", end: str = "", x: str = "elo_diff", y: str = "xg_diff_form_last_5", minimum: float | None = None, maximum: float | None = None):
    if x not in ANALYSIS_METRICS or y not in ANALYSIS_METRICS:
        raise HTTPException(422, "Choose a listed feature")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise HTTPException(422, "Minimum must not exceed maximum")
    path=PROCESSED_DIR / "match_features.csv"
    df=analysis_data((path.stat().st_mtime_ns, path.stat().st_size)).copy()
    if season: df=df[df.season.eq(season)]
    if team: df=df[df.home_team_id.eq(team)|df.away_team_id.eq(team)]
    if start: df=df[df.date.ge(start)]
    if end: df=df[df.date.le(end)]
    if minimum is not None: df=df[df[x].ge(minimum)]
    if maximum is not None: df=df[df[x].le(maximum)]
    total_filtered=len(df)
    df=df.dropna(subset=[x,y])
    values=df[x].dropna()
    counts, edges=np.histogram(values, bins=12) if len(values) else ([], [])
    bins=[{"from":float(edges[i]),"to":float(edges[i+1]),"count":int(n)} for i,n in enumerate(counts)]
    # Outcome shares by equal-count groups of the horizontal feature (fewer groups when values tie).
    outcomes=[]
    if len(df) >= 30:
        groups=pd.qcut(df[x], q=min(6, len(df)//30), duplicates="drop")
        for interval, part in df.groupby(groups, observed=True):
            shares=part.result_label.value_counts(normalize=True)
            outcomes.append({"from":float(part[x].min()),"to":float(part[x].max()),"count":len(part),"home":float(shares.get("H",0)),"draw":float(shares.get("D",0)),"away":float(shares.get("A",0))})
    columns=list(dict.fromkeys(["match_id","date","home_team_id","away_team_id",x,y,"result_label"]))
    points=df.dropna(subset=[x,y])
    return {"metrics": ANALYSIS_METRICS, "total":total_filtered, "plotted":len(points), "records":clean(points[columns]), "histogram": bins, "outcomes": outcomes, "summary": None if values.empty else {"count":int(values.count()),"min":float(values.min()),"q25":float(values.quantile(.25)),"median":float(values.median()),"q75":float(values.quantile(.75)),"max":float(values.max())}, "note":"Calculated pre-match features. Outcomes are descriptive comparisons, not evidence that a feature causes a result. Historical feature coverage starts in 2020/21."}
