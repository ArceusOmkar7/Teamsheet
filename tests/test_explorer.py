"""Read-only explorer contracts checked against local source rows."""
import io
import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.api.explorer import router, load_data, signature
from src.utils.config import PROCESSED_DIR

pytestmark = pytest.mark.skipif(not (PROCESSED_DIR / "match_features.csv").exists(), reason="data/ not built")

app = FastAPI(); app.include_router(router)
client = TestClient(app)

def test_archive_counts_and_pagination():
    matches, _ = load_data(signature())
    first = client.get("/explorer/query", params={"mode":"matches","limit":2}).json()
    second = client.get("/explorer/query", params={"mode":"matches","limit":2,"offset":2}).json()
    assert first["total_matched"] == len(matches)
    assert len(first["rows"]) == 2
    assert {r["match_id"] for r in first["rows"]}.isdisjoint(r["match_id"] for r in second["rows"])

def test_team_perspective_and_xg_missingness():
    matches, _ = load_data(signature())
    response = client.get("/explorer/query",params={"mode":"teams","team":"ARS","season":"2025-2026"}).json()
    row=response["rows"][0]
    source=matches[matches.season.eq("2025-2026")]
    expected=source.loc[source.home_team_id.eq("ARS"),"home_goals"].sum()+source.loc[source.away_team_id.eq("ARS"),"away_goals"].sum()
    assert row["goals"] == expected
    old=client.get("/explorer/query",params={"mode":"teams","season":"2005-2006"}).json()
    assert all(r["xg"] is None for r in old["rows"])

def test_player_identity_and_weighted_rates():
    _, players=load_data(signature())
    assert len(players)>0
    row=client.get("/explorer/query",params={"mode":"players","season":"2025-2026","per90":True}).json()["rows"][0]
    source=players[players.player_id.eq(row["entity"]) & players.season.eq("2025-2026")]
    assert abs(row["goals"]-90*source.goals.sum()/source.minutes.sum())<1e-8
    assert row["appearances"]==len(source)

def test_export_covers_full_filter_and_rejects_bad_paging():
    r=client.get("/explorer/query",params={"mode":"matches","season":"2025-2026","limit":2,"export":True})
    assert len(pd.read_csv(io.StringIO(r.text)))==380
    assert client.get("/explorer/query?limit=0").status_code==422


def test_selected_entities_and_date_validation():
    r=client.get("/explorer/query",params={"mode":"players","season":"2025-2026","entities":"UND_8260,UND_1250"}).json()
    assert len(r["rows"]) > 0
    assert set(x["entity"] for x in r["trend"]) <= {"UND_8260","UND_1250"}
    assert client.get("/explorer/query?start=2026-10-20&end=2026-10-01").status_code==422


def test_old_feature_query_counts_and_proxy_retirement():
    from src.api.routes import router as api_router
    legacy_app=FastAPI(); legacy_app.include_router(api_router)
    legacy=TestClient(legacy_app)
    result=legacy.get("/api/data/features/query?limit=2").json()
    assert len(result["records"])==2
    assert result["total_matched"]>2
    assert legacy.get("/api/data/teams/tactical-profile?team_code=ARS").status_code==410


def test_advanced_distribution_and_coverage_matrix():
    data=client.get("/explorer/analysis",params={"season":"2025-2026"}).json()
    assert data["plotted"]==380
    assert sum(b["count"] for b in data["histogram"])==data["summary"]["count"]
    assert data["summary"]["min"]<=data["summary"]["q25"]<=data["summary"]["median"]<=data["summary"]["q75"]<=data["summary"]["max"]
    assert client.get("/explorer/analysis?x=unsourced_running_distance").status_code==422
    coverage=client.get("/explorer/options").json()["coverage_by_season"]
    assert sum(r["results"] for r in coverage)==len(load_data(signature())[0])


def test_ranking_follows_requested_metric():
    rows=client.get("/explorer/query",params={"mode":"players","season":"2025-2026","sort_by":"assists"}).json()["rows"]
    values=[r["assists"] for r in rows]
    assert values==sorted(values,reverse=True)


def test_analysis_distribution_uses_same_sample_as_points(monkeypatch):
    import src.api.explorer as module
    frame=pd.read_csv(module.PROCESSED_DIR / "match_features.csv").head(3).copy()
    frame.loc[frame.index[0],"xg_diff_form_last_5"]=float("nan")
    monkeypatch.setattr(module,"analysis_data",lambda version:frame)
    report=client.get("/explorer/analysis").json()
    assert report["total"]==3
    assert report["plotted"]==2
    assert len(report["records"])==report["summary"]["count"]==sum(b["count"] for b in report["histogram"])==2


def test_match_statistics_and_market_points_follow_source_rows():
    from src.api.explorer import e0_files
    raw=pd.read_csv([p for p in e0_files() if p.name=="E0_2526.csv"][0], encoding="utf-8-sig")
    rows=client.get("/explorer/query",params={"mode":"matches","season":"2025-2026","limit":200}).json()["rows"]
    from src.data_collection.historical_backfill import team_id
    raw["match_id"]="2025_"+raw.HomeTeam.map(team_id)+"_VS_"+raw.AwayTeam.map(team_id)
    row=next(r for r in rows if r["match_id"].startswith("2025_ARS_VS_"))
    source=raw.set_index("match_id").loc[row["match_id"]]
    assert (row["home_shots"], row["away_yellow_cards"], row["b365_home"]) == (source.HS, source.AY, source.B365H)
    inverse=1/source[["B365H","B365D","B365A"]].astype(float)
    assert abs(row["market_home_prob"]-inverse.B365H/inverse.sum())<1e-9
    team=client.get("/explorer/query",params={"mode":"teams","season":"2025-2026","team":"ARS"}).json()["rows"][0]
    games=client.get("/explorer/query",params={"mode":"teams","season":"2025-2026","entities":"ARS","detail":True}).json()["rows"]
    assert abs(team["market_points"]-sum(g["market_points"] for g in games))<1e-9
    assert team["wins"]*3+team["draws"]==team["points"] and team["wins"]+team["draws"]+team["losses"]==team["games"]


def test_squad_value_is_dated_at_first_match_and_old_market_average_stays_missing():
    values=client.get("/explorer/squad-values",params={"team":"ARS"}).json()["rows"]
    matches,_=load_data(signature())
    first=matches[(matches.season=="2025-2026") & ((matches.home_team_id=="ARS")|(matches.away_team_id=="ARS"))].date.min()
    assert next(v for v in values if v["season"]=="2025-2026")["as_of"]==first
    old=client.get("/explorer/query",params={"mode":"matches","season":"2010-2011","limit":5}).json()["rows"]
    assert all(r["avg_home"] is None and r["b365_home"] is not None for r in old)


def test_analysis_outcome_groups_cover_plotted_rows():
    data=client.get("/explorer/analysis",params={"season":"2025-2026","x":"odds_elo_diff","y":"implied_home_prob"}).json()
    assert data["plotted"]==380 and sum(g["count"] for g in data["outcomes"])==380
    assert all(abs(g["home"]+g["draw"]+g["away"]-1)<1e-9 for g in data["outcomes"])


def test_upset_order_uses_market_probability_of_actual_result():
    rows=client.get("/explorer/query",params={"mode":"matches","season":"2025-2026","sort_by":"upset","limit":20}).json()["rows"]
    probs=[r["result_market_prob"] for r in rows]
    assert probs==sorted(probs)
    r=rows[0]
    assert r["result_market_prob"]==r[{"H":"market_home_prob","D":"market_draw_prob","A":"market_away_prob"}[r["result_label"]]]
