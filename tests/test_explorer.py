"""Read-only explorer contracts checked against local source rows."""
import io
import pandas as pd
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.api.explorer import router, load_data, signature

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
