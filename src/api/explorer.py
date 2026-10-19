"""Read-only explorer over verified local archives; no model or ledger mutations.
Inputs: local result and player CSVs. Outputs: filtered rows, aggregates, CSV.
Run: uvicorn src.api.main:app
"""
from functools import lru_cache
from pathlib import Path
import io
import json
import pandas as pd
import numpy as np
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from src.utils.config import PROCESSED_DIR, RAW_STATS_DIR
from src.preprocessing.entity_resolver import resolve_team_id, FULL_TEAM_NAMES
from src.data_collection.historical_backfill import HISTORICAL_ALIASES
TEAM_LABELS = {**{code: name for name, code in HISTORICAL_ALIASES.items()}, **FULL_TEAM_NAMES}

router = APIRouter(prefix="/explorer", tags=["explorer"])
ROOT = PROCESSED_DIR.parent.parent
FILES = [PROCESSED_DIR / "matches.csv", ROOT / "data/phase_b/history.csv", PROCESSED_DIR / "player_features.csv", RAW_STATS_DIR / "understat_player_match_logs_raw.csv", ROOT / "data/raw/availability/fpl_bootstrap_raw.json", PROCESSED_DIR / "player_crosswalk.csv", ROOT / "data/raw/football_data/combined_football_data.csv"]

def signature():
    return tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in FILES if p.exists())

@lru_cache(maxsize=2)
def load_data(version):
    recent = pd.read_csv(FILES[0])
    history = pd.read_csv(FILES[1]) if FILES[1].exists() else recent.iloc[:0]
    overlap=recent.merge(history, on="match_id", suffixes=("_recent", "_history"))
    for field in ["date", "home_team_id", "away_team_id", "home_goals", "away_goals"]:
        if not overlap[field+"_recent"].eq(overlap[field+"_history"]).all():
            raise HTTPException(503, "Result archives disagree; reconcile source records before exploration")
    matches = pd.concat([recent, history], ignore_index=True).drop_duplicates("match_id", keep="first")
    matches = matches[["match_id", "season", "date", "home_team_id", "away_team_id", "home_goals", "away_goals", "home_xg", "away_xg"]].copy()
    if FILES[6].exists():
        stats = pd.read_csv(FILES[6])
        stats["match_id"] = stats.Season.astype(str).str[:4] + "_" + stats.HomeTeam.map(resolve_team_id) + "_VS_" + stats.AwayTeam.map(resolve_team_id)
        stat_cols = [c for c in ["HS", "AS", "HST", "AST", "HC", "AC", "HF", "AF", "HY", "AY", "HR", "AR", "B365H", "B365D", "B365A"] if c in stats]
        matches = matches.merge(stats[["match_id", *stat_cols]].drop_duplicates("match_id"), on="match_id", how="left", validate="one_to_one")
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

def clean(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso"))

@router.get("/options")
def options():
    matches, players = load_data(signature())
    return {"seasons": sorted(matches.season.unique(), reverse=True), "teams": sorted(set(matches.home_team_id)|set(matches.away_team_id)), "names": TEAM_LABELS, "roles": sorted(players.role_group.dropna().unique()), "matches": len(matches), "player_rows": len(players), "latest_result": matches.date.max(), "coverage_by_season": [{"season": season, "results": len(group), "xg": int(group.home_xg.notna().sum()), "player_appearances": int(players.season.eq(season).sum())} for season, group in matches.groupby("season")], "note": "Player history covers eligible appearances only. xG coverage varies; FPL prices and photos describe the current snapshot."}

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
    matches, players = load_data(signature())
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
        metrics = ["goals", "assists", "xg", "xa", "shots", "key_passes", "xg_chain", "xg_buildup"]
        df["entity"] = df.player_id
        df["label"] = df.name
    elif mode == "teams":
        home = df.assign(entity=df.home_team_id, opponent=df.away_team_id, goals=df.home_goals, conceded=df.away_goals, xg=df.home_xg, xga=df.away_xg, side="home")
        away = df.assign(entity=df.away_team_id, opponent=df.home_team_id, goals=df.away_goals, conceded=df.home_goals, xg=df.away_xg, xga=df.home_xg, side="away")
        df = pd.concat([home, away], ignore_index=True)
        if entities: df = df[df.entity.isin(entities.split(",")[:4])]
        if team: df = df[df.entity == team]
        if venue: df = df[df.side == venue]
        if search: df = df[(df.entity + " " + df.entity.map(TEAM_LABELS).fillna("")).str.contains(search, case=False, regex=False)]
        df["label"] = df.entity
        df["points"] = (df.goals > df.conceded)*3 + (df.goals == df.conceded)*1
        for field, hc, ac in [("shots","HS","AS"),("shots_on_target","HST","AST"),("corners","HC","AC"),("fouls","HF","AF")]:
            df[field] = df[hc].where(df.side.eq("home"), df[ac]) if hc in df else float("nan")
        metrics = ["goals", "conceded", "xg", "xga", "points", "shots", "shots_on_target", "corners", "fouls"]
    else:
        if team: df = df[(df.home_team_id == team)|(df.away_team_id == team)]
        if venue and team: df = df[df["home_team_id" if venue == "home" else "away_team_id"] == team]
        if search: df = df[df.astype(str).agg(" ".join, axis=1).str.contains(search, case=False, regex=False)]
        df = df.sort_values(["date", "match_id"], ascending=[False, True])
        metrics = ["home_goals", "away_goals", "home_xg", "away_xg"]
    coverage = {c: {"available": int(df[c].notna().sum()), "total": len(df)} for c in metrics}
    if detail:
        return {"rows": clean(df.sort_values("date", ascending=False)), "source": "Understat" if mode == "players" else "Football-Data / Understat"}
    if mode != "matches":
        grouped = df.groupby("entity", sort=False)
        sums = grouped[metrics].sum(min_count=1)
        sums["appearances" if mode == "players" else "games"] = grouped.size()
        sums["label"] = grouped.label.first()
        if mode == "players":
            sums["minutes"] = grouped.minutes.sum()
            sums["photo"] = grouped.photo.first()
            sums["fpl_price"] = grouped.fpl_price.first()
            for field in ["fpl_current_club", "fpl_position", "fpl_status", "fpl_news"]:
                sums[field] = grouped[field].first()
            sums = sums[sums.minutes >= minimum_minutes]
            df = df[df.entity.isin(sums.index)]
            if per90:
                sums[metrics] = sums[metrics].div(sums.minutes.where(sums.minutes > 0), axis=0)*90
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
    return {"total_matched": len(rows), "observations": len(df), "coverage": coverage, "rows": clean(rows.iloc[offset:offset+limit]), "trend": trend, "units": "per90" if mode == "players" and per90 else "totals", "source": "Understat" if mode == "players" else "Football-Data results / Understat xG", "latest_result": None if df.empty else str(df.date.max())}


ANALYSIS_METRICS = {"elo_diff": {"label": "Home minus away Elo", "unit": "Elo points", "definition": "Calculated team strength difference before the match."}, "points_diff_last_5": {"label": "Recent points difference", "unit": "points", "definition": "Home minus away points from each club's previous five games."}, "xg_diff_form_last_5": {"label": "Recent xG difference", "unit": "xG", "definition": "Difference between prior rolling team xG form measures."}, "rest_days_diff": {"label": "Rest difference", "unit": "days", "definition": "Home minus away days since the previous match."}, "home_team_elo": {"label": "Home Elo", "unit": "Elo points", "definition": "Calculated home team strength before kickoff."}, "away_team_elo": {"label": "Away Elo", "unit": "Elo points", "definition": "Calculated away team strength before kickoff."}}

@lru_cache(maxsize=2)
def analysis_data(version):
    return pd.read_csv(PROCESSED_DIR / "match_features.csv")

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
    columns=list(dict.fromkeys(["match_id","date","home_team_id","away_team_id",x,y,"result_label"]))
    points=df.dropna(subset=[x,y])
    return {"metrics": ANALYSIS_METRICS, "total":total_filtered, "plotted":len(points), "records":clean(points[columns]), "histogram": bins, "summary": None if values.empty else {"count":int(values.count()),"min":float(values.min()),"q25":float(values.quantile(.25)),"median":float(values.median()),"q75":float(values.quantile(.75)),"max":float(values.max())}, "note":"Calculated pre-match features. Outcomes are descriptive comparisons, not evidence that a feature causes a result. Historical feature coverage starts in 2020/21."}
