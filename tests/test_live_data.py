"""Live-ingestion regression tests; all constructed fixtures stay in pytest tmp paths."""

from types import SimpleNamespace
import hashlib
import json
from pathlib import Path
import pandas as pd
import pytest

from src.data_collection import update_pipeline as pipeline
from src.data_collection.understat_player_fetcher import IngestionError, fetch_player_logs, merge_into_raw


def test_remote_change_is_not_hidden_by_stale_local_csv(tmp_path, monkeypatch):
    pd.DataFrame({"Date": ["01/10/2026"], "HomeTeam": ["Arsenal"], "AwayTeam": ["Chelsea"]}).to_csv(tmp_path / "E0_2627.csv", index=False)
    monkeypatch.setattr(pipeline, "RAW_FOOTBALL_DATA_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "FOOTBALL_DATA_SEASONS", {"2026-2027": "2627"})
    monkeypatch.setattr(pipeline, "get_latest_db_info", lambda: {"latest_date": pd.Timestamp("2026-10-01").date(), "total_matches": 1, "latest_season": "2026-2027"})
    monkeypatch.setattr(pipeline.requests, "head", lambda *a, **k: SimpleNamespace(status_code=200, headers={"Last-Modified": "Mon, 12 Oct 2026 22:48:44 GMT"}))
    result = pipeline.check_for_missing_data()
    assert result["status"] == "DELTA_DETECTED"
    assert "2026-2027" in result["missing_seasons"]


class InvalidPlayerSource:
    def read_schedule(self, **kwargs):
        return pd.DataFrame({"game_id": [1]})

    def read_player_match_stats(self, **kwargs):
        return pd.DataFrame({"game_id": [1], "player_id": [1], "team_id": [1], "minutes": [90]})


def test_anomalous_player_batch_is_not_persisted_as_done(tmp_path):
    path = tmp_path / "logs.csv"
    with pytest.raises(IngestionError):
        fetch_player_logs(["2627"], out_path=path, understat=InvalidPlayerSource(), pause=0)
    assert not path.exists()


def test_merge_refuses_invalid_player_batches(tmp_path):
    new = tmp_path / "new.csv"
    raw = tmp_path / "raw.csv"
    pd.DataFrame({"game_id": [1], "player_id": [1], "team_id": [1], "minutes": [90]}).to_csv(new, index=False)
    with pytest.raises(IngestionError):
        merge_into_raw(new, raw)
    assert not raw.exists()


def test_http_validator_is_bound_to_file_content(tmp_path):
    from src.data_collection.football_data_fetcher import remote_matches_cache
    path = tmp_path / "E0.csv"
    path.write_bytes(b"test fixture,not project data")
    meta = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "etag": '"unit-v1"', "last_modified": None}
    (tmp_path / "E0.csv.http.json").write_text(json.dumps(meta))
    assert remote_matches_cache(path, {"ETag": '"unit-v1"'})
    assert not remote_matches_cache(path, {"ETag": '"unit-v2"'})
    assert not remote_matches_cache(path, {})
    path.write_bytes(b"changed test fixture")
    assert not remote_matches_cache(path, {"ETag": '"unit-v1"'})


def test_network_failure_never_reports_up_to_date(monkeypatch):
    monkeypatch.setattr(pipeline, "get_latest_db_info", lambda: {"latest_date": pd.Timestamp("2026-10-12").date(), "total_matches": 1, "latest_season": "2026-2027"})
    def fail(*args, **kwargs):
        raise ConnectionError("unit network failure")
    monkeypatch.setattr(pipeline.requests, "head", fail)
    assert pipeline.check_for_missing_data()["status"] == "REMOTE_UNVERIFIED"


def test_ingestion_records_check_time_without_inventing_result_date(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(pipeline, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "_run_ingestion_pipeline", lambda *args: {
        "success": False, "updated": False, "latest_db_date": "2026-10-12",
        "data_quality": {"understat_results_not_in_processed": 5}})
    result = pipeline.run_ingestion_pipeline(evaluate_live=False)
    state = json.loads((tmp_path / "ingestion_status.json").read_text())
    assert result["success"] is False
    assert state["status"] == "incomplete"
    assert state["completed_at_utc"] >= state["started_at_utc"]
    assert state["latest_result_date"] == "2026-10-12"
    assert result["data_quality"]["last_ingestion"]["completed_at_utc"] == state["completed_at_utc"]
    assert result["data_quality"]["last_ingestion"]["status"] == "incomplete"
    assert "5 Understat results" in capsys.readouterr().out


def test_ingestion_failure_is_persisted_and_raised(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "PROCESSED_DIR", tmp_path)
    def fail(*args):
        raise RuntimeError("unit source failure")
    monkeypatch.setattr(pipeline, "_run_ingestion_pipeline", fail)
    with pytest.raises(RuntimeError, match="unit source failure"):
        pipeline.run_ingestion_pipeline()
    state = json.loads((tmp_path / "ingestion_status.json").read_text())
    assert state["status"] == "failed"
    assert state["completed_at_utc"]
    assert state["errors"] == ["unit source failure"]


def test_verified_cache_with_unmerged_results_reports_source_gap(tmp_path, monkeypatch):
    from src.data_collection import data_quality
    pd.DataFrame({"Date": ["12/10/2026"], "HomeTeam": ["Arsenal"], "AwayTeam": ["Chelsea"]}).to_csv(tmp_path / "E0_2627.csv", index=False)
    monkeypatch.setattr(pipeline, "RAW_FOOTBALL_DATA_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "FOOTBALL_DATA_SEASONS", {"2026-2027": "2627"})
    monkeypatch.setattr(pipeline, "get_latest_db_info", lambda: {"latest_date": pd.Timestamp("2026-10-12").date()})
    monkeypatch.setattr(pipeline.requests, "head", lambda *a, **k: SimpleNamespace(status_code=200, headers={}))
    monkeypatch.setattr(pipeline, "remote_matches_cache", lambda *a: True)
    monkeypatch.setattr(data_quality, "coverage_report", lambda: {"processed_data_complete": False})
    assert pipeline.check_for_missing_data()["status"] == "SOURCE_GAP"


def test_invalid_download_does_not_overwrite_last_good_csv(tmp_path, monkeypatch):
    from src.data_collection import football_data_fetcher as fetcher
    path = tmp_path / "E0_2627.csv"
    path.write_bytes(b"last good source fixture")
    monkeypatch.setattr(fetcher, "RAW_FOOTBALL_DATA_DIR", tmp_path)
    monkeypatch.setattr(fetcher, "FOOTBALL_DATA_SEASONS", {"2026-2027": "2627"})
    monkeypatch.setattr(fetcher.requests, "get", lambda *a, **k: SimpleNamespace(content=b"<html>bad response</html>", raise_for_status=lambda: None))
    with pytest.raises(ValueError, match="Invalid"):
        fetcher.fetch_football_data()
    assert path.read_bytes() == b"last good source fixture"


def test_understat_schedule_refresh_replaces_future_placeholder(tmp_path, monkeypatch):
    import sys
    old = pd.DataFrame({"game_id": [1], "is_result": [False]})
    old.to_csv(tmp_path / "understat_matches_raw.csv", index=False)
    source = SimpleNamespace(read_schedule=lambda: pd.DataFrame({"game_id": [1], "is_result": [True]}))
    monkeypatch.setitem(sys.modules, "soccerdata", SimpleNamespace(Understat=lambda **kwargs: source))
    monkeypatch.setattr(pipeline, "RAW_STATS_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "fetch_player_logs", lambda *a, **k: {})
    monkeypatch.setattr(pipeline, "merge_into_raw", lambda: 0)
    assert pipeline.sync_understat_delta(["2026-2027"]) == []
    assert bool(pd.read_csv(tmp_path / "understat_matches_raw.csv").is_result.iloc[0])


def _stale_league_cache_source(refreshed_schedule):
    """Mimics soccerdata: an empty frame indexed by column names until the league list is refreshed."""
    state = {"refreshed": False}
    def read_schedule():
        if state["refreshed"]:
            return refreshed_schedule
        return pd.DataFrame(index=["league", "season", "game"])
    def read_leagues(no_cache=False):
        state["refreshed"] = no_cache
    return SimpleNamespace(read_schedule=read_schedule, _read_leagues=read_leagues)


def test_stale_understat_league_cache_is_refreshed_once(tmp_path, monkeypatch):
    import sys
    source = _stale_league_cache_source(pd.DataFrame({"game_id": [7], "is_result": [True]}))
    monkeypatch.setitem(sys.modules, "soccerdata", SimpleNamespace(Understat=lambda **kwargs: source))
    monkeypatch.setattr(pipeline, "RAW_STATS_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "fetch_player_logs", lambda *a, **k: {})
    monkeypatch.setattr(pipeline, "merge_into_raw", lambda: 0)
    assert pipeline.sync_understat_delta(["2026-2027"]) == []
    assert pd.read_csv(tmp_path / "understat_matches_raw.csv").game_id.tolist() == [7]


def test_empty_understat_schedule_never_corrupts_raw_matches(tmp_path, monkeypatch):
    import sys
    original = pd.DataFrame({"game_id": [1], "is_result": [True]})
    original.to_csv(tmp_path / "understat_matches_raw.csv", index=False)
    source = SimpleNamespace(read_schedule=lambda: pd.DataFrame(index=["league", "season", "game"]),
                             _read_leagues=lambda no_cache=False: None)
    monkeypatch.setitem(sys.modules, "soccerdata", SimpleNamespace(Understat=lambda **kwargs: source))
    monkeypatch.setattr(pipeline, "RAW_STATS_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "fetch_player_logs", lambda *a, **k: {})
    monkeypatch.setattr(pipeline, "merge_into_raw", lambda: 0)
    errors = pipeline.sync_understat_delta(["2026-2027"])
    assert any("no schedule" in e for e in errors)
    assert pd.read_csv(tmp_path / "understat_matches_raw.csv").equals(original)


def test_api_reports_data_incompleteness_separately_from_liveness(monkeypatch):
    from src.api.routes import health_check, get_data_coverage
    from src.data_collection import data_quality
    monkeypatch.setattr(data_quality, "coverage_report", lambda: {"processed_data_complete": False, "status": "incomplete"})
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))
    result = health_check(request)
    assert result["status"] == "online"
    assert result["data_quality"]["processed_data_complete"] is False
    assert get_data_coverage()["status"] == "incomplete"


def test_coverage_resolves_understat_and_canonical_match_ids(tmp_path):
    from src.data_collection.data_quality import coverage_report
    processed, raw = tmp_path / "processed", tmp_path / "raw"
    processed.mkdir()
    raw.mkdir()
    canonical = "2026_ARS_VS_CHE"
    pd.DataFrame([dict(match_id=canonical, season="2026-2027", date="2026-10-12",
                       home_team_id="ARS", away_team_id="CHE", home_xg=1., away_xg=1.)]).to_csv(processed / "matches.csv", index=False)
    pd.DataFrame([dict(match_id="M_123", team_id=t, player_id=f"{t}_{i}")
                  for t in ["ARS", "CHE"] for i in range(11)]).to_csv(processed / "player_match_stats.csv", index=False)
    pd.DataFrame({"match_id": [canonical]}).to_csv(processed / "match_features.csv", index=False)
    pd.DataFrame([dict(game_id=123, season_id=2026, home_team="Arsenal", away_team="Chelsea", is_result=True)]).to_csv(raw / "understat_matches_raw.csv", index=False)
    report = coverage_report(processed, raw)
    assert report["missing_player_matches"] == 0
    assert report["processed_data_complete"]


def test_coverage_uses_verified_live_results_instead_of_stale_raw_cache(tmp_path, monkeypatch):
    from src.data_collection import data_quality
    processed, raw = tmp_path / "processed", tmp_path / "raw"
    processed.mkdir()
    raw.mkdir()
    canonical = "2026_ARS_VS_CHE"
    pd.DataFrame([dict(match_id=canonical, season="2026-2027", date="2026-10-12",
                       home_team_id="ARS", away_team_id="CHE", home_xg=1., away_xg=1.)]).to_csv(processed / "matches.csv", index=False)
    pd.DataFrame([dict(match_id="M_123", team_id=t, player_id=f"{t}_{i}")
                  for t in ["ARS", "CHE"] for i in range(11)]).to_csv(processed / "player_match_stats.csv", index=False)
    pd.DataFrame({"match_id": [canonical]}).to_csv(processed / "match_features.csv", index=False)
    pd.DataFrame([dict(game_id=123, season_id=2026, home_team="Arsenal", away_team="Chelsea", is_result=True)]).to_csv(raw / "understat_matches_raw.csv", index=False)
    (processed / "source_reconciliation.json").write_text(json.dumps({"snapshot": "unit-snapshot"}))
    monkeypatch.setattr(data_quality, "source_reconciliation", lambda path: {
        "season": "2026-2027", "captured_at_utc": "2026-10-18T15:29:00+00:00",
        "result_match_ids": [canonical, "2026_BOU_VS_SUN"],
        "latest_result_date": "2026-10-18", "pending": [], "coverage": {}})
    report = data_quality.coverage_report(processed, raw)
    assert report["understat_completed_matches"] == 2
    assert report["understat_results_not_in_processed"] == 1
    assert report["unmerged_result_match_ids"] == ["2026_BOU_VS_SUN"]
    assert report["coverage_source"] == "verified_live_snapshot"
    assert report["latest_result_date"] == "2026-10-12"
    assert report["latest_source_result_date"] == "2026-10-18"
    assert report["processed_data_complete"] is False
    # A damaged snapshot cannot silently fall back to a stale complete cache.
    def corrupt(path):
        raise ValueError("Source hash changed")
    monkeypatch.setattr(data_quality, "source_reconciliation", corrupt)
    report = data_quality.coverage_report(processed, raw)
    assert report["status"] == "unverified"
    assert report["processed_data_complete"] is False
    assert "Source hash changed" in report["errors"][0]


def test_coverage_relocates_transferred_windows_snapshot_pointer(tmp_path, monkeypatch):
    from src.data_collection import data_quality
    processed, raw = tmp_path / "processed", tmp_path / "raw"
    processed.mkdir()
    raw.mkdir()
    canonical = "2026_ARS_VS_CHE"
    pd.DataFrame([dict(match_id=canonical, season="2026-2027", date="2026-10-12",
                       home_team_id="ARS", away_team_id="CHE", home_xg=1., away_xg=1.)]).to_csv(processed / "matches.csv", index=False)
    pd.DataFrame([dict(match_id="M_123", team_id=team, player_id=f"{team}_{idx}")
                  for team in ["ARS", "CHE"] for idx in range(11)]).to_csv(processed / "player_match_stats.csv", index=False)
    pd.DataFrame({"match_id": [canonical]}).to_csv(processed / "match_features.csv", index=False)
    pd.DataFrame([dict(game_id=123, season_id=2026, home_team="Arsenal", away_team="Chelsea", is_result=True)]).to_csv(raw / "understat_matches_raw.csv", index=False)
    snapshot = tmp_path / "live_evaluation" / "snapshots" / "20261101T054337Z_fce0341f"
    snapshot.mkdir(parents=True)
    (processed / "source_reconciliation.json").write_text(json.dumps({
        "snapshot": r"D:\\transferred-project\\data\\live_evaluation\\snapshots\\20261101T054337Z_fce0341f"}))
    seen = []
    monkeypatch.setattr(data_quality, "source_reconciliation", lambda path: seen.append(Path(path)) or {
        "season": "2026-2027", "captured_at_utc": "2026-11-01T05:43:37+00:00",
        "result_match_ids": [canonical], "latest_result_date": "2026-10-12", "pending": [], "coverage": {}})

    report = data_quality.coverage_report(processed, raw)

    assert seen == [snapshot]
    assert report["coverage_source"] == "verified_live_snapshot"
    assert report["status"] == "complete"


def test_optional_player_measurements_stay_missing_and_legacy_index_is_explicit():
    from src.preprocessing.build_schema import observed_understat_counts, calculate_performance_score
    fields = observed_understat_counts({"shots": 5, "yellow_cards": 0})
    assert pd.isna(fields["shots_on_target"])
    assert pd.isna(fields["red_cards"])
    assert fields["yellow_cards"] == 0
    # Preserve the declared legacy index without passing a proxy off as observed SOT.
    index = calculate_performance_score(dict(minutes_played=90, goals=1, shot_activity_proxy=2, **fields))
    assert index == 7.0


def test_player_projection_does_not_run_with_unsourced_required_history():
    from src.models.predict_fixture import FixturePredictor
    predictor = FixturePredictor.__new__(FixturePredictor)
    predictor.player_projection_warning = "Required observed history missing"
    assert predictor._predict_team_players("ARS", "unit") == []


def test_no_upcoming_fixtures_are_invented_without_a_source(tmp_path, monkeypatch):
    import src.pipeline.fixture_pipeline as fixture_pipeline
    monkeypatch.setattr(fixture_pipeline, "SNAPSHOTS_DIR", tmp_path / "no-snapshots")
    assert fixture_pipeline.get_upcoming_fixture_slate(tmp_path / "does-not-exist.sqlite") == []


def test_real_player_windows_preserve_unobserved_sot():
    from src.utils.config import PROCESSED_DIR
    from src.features.player_features import compute_player_features
    from src.features.elo import compute_pre_match_elo
    if not (PROCESSED_DIR / "player_match_stats.csv").exists():
        pytest.skip("Requires locally ingested real observations")
    stats = pd.read_csv(PROCESSED_DIR / "player_match_stats.csv")
    player = stats.player_id.iloc[0]
    sample = stats[stats.player_id.eq(player)].head(6).copy()
    sample["shots_on_target"] = float("nan")  # explicitly unavailable measurement
    matches = pd.read_csv(PROCESSED_DIR / "matches.csv")
    features = compute_player_features(sample, matches, pd.read_csv(PROCESSED_DIR / "players.csv"),
                                       pd.read_csv(PROCESSED_DIR / "player_labels.csv"),
                                       pd.read_csv(PROCESSED_DIR / "team_features.csv"), compute_pre_match_elo(matches))
    assert features.shots_on_target_last_5.iloc[1:].isna().all()


def test_live_evaluation_hook_surfaces_failure_without_claiming_success(monkeypatch):
    from src.pipeline import live_evaluation
    def fail():
        raise ValueError("unit missing xG")
    monkeypatch.setattr(live_evaluation, "run", fail)
    result = pipeline._with_live_evaluation({"success": True}, True)
    assert result["success"] is False
    assert result["live_evaluation"]["status"] == "blocked"
    assert "missing xG" in result["live_evaluation"]["error"]
    assert pipeline._with_live_evaluation({"success": True}, False) == {"success": True}


def test_ingestion_summary_uses_post_capture_coverage(tmp_path, monkeypatch):
    from src.pipeline import live_evaluation
    from src.data_collection import data_quality
    monkeypatch.setattr(pipeline, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(live_evaluation, "run", lambda: {"snapshot": "unit-new-snapshot"})
    monkeypatch.setattr(data_quality, "source_reconciliation", lambda path: {"snapshot": path})
    monkeypatch.setattr(data_quality, "coverage_report", lambda: {
        "processed_data_complete": False, "understat_results_not_in_processed": 8})
    def run(*args):
        return pipeline._with_live_evaluation({"success": False, "latest_db_date": "2026-10-12",
                                             "data_quality": {"understat_results_not_in_processed": 5}}, True)
    monkeypatch.setattr(pipeline, "_run_ingestion_pipeline", run)
    result = pipeline.run_ingestion_pipeline()
    assert result["data_quality"]["understat_results_not_in_processed"] == 8
    state = json.loads((tmp_path / "ingestion_status.json").read_text())
    assert state["source_gap_matches"] == 8
