"""Tests for the FotMob fetcher: buildId refresh, wrong-match guard, cache reuse, retries, stop-on-block."""

import pandas as pd
import pytest

from src.data_collection import fotmob_fetcher as fm


class FakeResponse:
    def __init__(self, status_code, payload=None, text="", headers=None):
        self.status_code, self._payload, self.text, self.headers = status_code, payload, text, headers or {}

    def json(self):
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


class FakeSite:
    """Serves the home page (buildId) and /_next/data routes; records every URL requested."""

    def __init__(self, pages, build_id="b1", errors=None):
        self.pages, self.build_id, self.errors, self.calls = pages, build_id, errors or {}, []

    def session(self):
        site = self

        class Session:
            headers = {}

            def get(self, url, params=None, timeout=None):
                site.calls.append(url)
                if url == fm.BASE_URL + "/":
                    return FakeResponse(200, text=f'<script>{{"buildId":"{site.build_id}"}}</script>')
                if site.errors.get(url):
                    return site.errors[url].pop(0)
                prefix = f"{fm.BASE_URL}/_next/data/{site.build_id}/"
                route = url[len(prefix):-len(".json")] if url.startswith(prefix) else None
                if route in site.pages:
                    return FakeResponse(200, {"pageProps": site.pages[route]})
                return FakeResponse(404)
        return Session()


def _match(match_id, home_coach="Coach A", finished=True):
    return {"general": {"matchId": str(match_id), "finished": finished, "matchTimeUTCDate": "2011-01-01T12:45:00.000Z",
                        "coverageLevel": "lower"},
            "header": {"teams": [{"id": 1, "name": "Home", "score": 1}, {"id": 2, "name": "Away", "score": 2}]},
            "content": {"lineup": {"homeTeam": {"coach": {"id": 10, "name": home_coach}, "starters": [{"id": 100}]},
                                   "awayTeam": {"coach": {"id": 20, "name": "Coach B"}, "subs": [{"id": 200}]}}}}


def _client(site):
    return fm.FotmobClient(session_factory=site.session, sleep=lambda s: None)


def test_parse_match_reads_teams_score_and_coaches():
    row = fm.parse_match(_match(840061, home_coach="Roberto Di Matteo"), 2010)
    assert row == {"match_id": 840061, "season": 2010, "kickoff_utc": "2011-01-01T12:45:00.000Z",
                   "coverage_level": "lower", "home_team_id": 1, "home_team": "Home", "home_score": 1,
                   "home_coach_id": 10, "home_coach": "Roberto Di Matteo", "away_team_id": 2, "away_team": "Away",
                   "away_score": 2, "away_coach_id": 20, "away_coach": "Coach B"}
    assert fm._lineup_people(_match(1)) == {"10", "20", "100", "200"}


def test_page_props_refreshes_a_stale_build_id_once():
    site = FakeSite({"match/5": _match(5)}, build_id="new")
    client = _client(site)
    client.build_id = "old"
    assert client.page_props("match/5")["general"]["matchId"] == "5"
    assert client.build_id == "new"


def test_page_props_reports_a_real_404_under_a_fresh_build_id():
    client = _client(FakeSite({}))
    with pytest.raises(fm.MissingPageError, match="404 for match/9"):
        client.page_props("match/9")


def test_page_props_retries_transient_errors_and_stops_on_403():
    url = f"{fm.BASE_URL}/_next/data/b1/match/5.json"
    site = FakeSite({"match/5": _match(5)}, errors={url: [FakeResponse(429), FakeResponse(503)]})
    assert _client(site).page_props("match/5")["general"]["matchId"] == "5"
    blocked = FakeSite({"match/5": _match(5)}, errors={url: [FakeResponse(403)]})
    with pytest.raises(fm.BlockedError):
        _client(blocked).page_props("match/5")


def test_fetch_pages_rejects_a_page_for_another_match(tmp_path):
    site = FakeSite({"match/5": _match(6), "match/7": _match(7, finished=False)})
    failures, missing = fm.fetch_pages(_client(site), "matches", ["5", "7", "8"], lambda i: f"match/{i}",
                                       fm._validate_match, tmp_path, workers=2)
    assert sorted(f["id"] for f in failures) == ["5", "7"]
    assert [m["id"] for m in missing] == ["8"]
    assert not (tmp_path / "matches").exists()


def test_a_player_without_a_profile_is_missing_not_failed(tmp_path):
    site = FakeSite({"players/1/player": {"data": None}, "players/2/player": {"data": {"id": 3}}})
    failures, missing = fm.fetch_pages(_client(site), "players", ["1", "2"], lambda i: f"players/{i}/player",
                                       fm._validate_player, tmp_path, workers=2)
    assert [m["id"] for m in missing] == ["1"] and [f["id"] for f in failures] == ["2"]


def test_fetch_pages_caches_and_skips_cached_ids(tmp_path):
    site = FakeSite({"match/5": _match(5)})
    client = _client(site)
    assert fm.fetch_pages(client, "matches", ["5"], lambda i: f"match/{i}", fm._validate_match, tmp_path, 2) == ([], [])
    n_calls = len(site.calls)
    fm.fetch_pages(client, "matches", ["5"], lambda i: f"match/{i}", fm._validate_match, tmp_path, 2)
    assert len(site.calls) == n_calls
    assert fm._read_cache(tmp_path / "matches" / "5.json.gz")["general"]["matchId"] == "5"


def test_a_block_on_any_worker_stops_the_run(tmp_path):
    url = f"{fm.BASE_URL}/_next/data/b1/match/5.json"
    site = FakeSite({"match/5": _match(5), "match/6": _match(6)}, errors={url: [FakeResponse(403)]})
    with pytest.raises(fm.BlockedError):
        fm.fetch_pages(_client(site), "matches", ["5", "6"], lambda i: f"match/{i}", fm._validate_match,
                       tmp_path, workers=1)


def test_fetch_all_skips_abandoned_matches_and_reports_missing_pages(tmp_path):
    def fixture(i, **status):
        return {"id": str(i), "home": {"id": "1"}, "away": {"id": "2"}, "status": {"finished": True, **status}}
    route = "leagues/47/fixtures/premier-league"
    fixtures = {"details": {"selectedSeason": "2023/2024"},
                "fixtures": {"allMatches": [fixture(5), fixture(6, cancelled=True), fixture(7)]}}
    site = FakeSite({route: fixtures, "match/5": _match(5), "match/6": _match(6),
                     "teams/1/overview/team": {"fallback": {"team-1": {}}},
                     "teams/2/overview/team": {"fallback": {"team-2": {}}}})
    matches = fm.fetch_all(2023, 2023, client=_client(site), out_dir=tmp_path, workers=2)
    assert matches.match_id.tolist() == [5]
    assert not any(url.endswith("/match/6.json") for url in site.calls)
    assert (tmp_path / "fotmob_missing.csv").read_text().splitlines()[1].startswith("matches,7,")
    captures = list((tmp_path / "roster_snapshots").glob("*/*.json.gz"))
    assert len(captures) == 2
    for capture in captures:
        payload = fm._read_cache(capture)
        assert payload["team_id"] == int(capture.parent.name)
        assert pd.Timestamp(payload["fetched_at_utc"]) == pd.Timestamp(capture.name.removesuffix(".json.gz"))


def test_fetch_fixtures_rejects_the_wrong_season(tmp_path):
    route = "leagues/47/fixtures/premier-league"
    site = FakeSite({route: {"details": {"selectedSeason": "2026/2027"}, "fixtures": {"allMatches": []}}})
    with pytest.raises(fm.IngestionError, match="returned season '2026/2027'"):
        fm.fetch_fixtures(_client(site), 2010, tmp_path, refresh=False)


def test_snapshot_saves_only_upcoming_unstarted_matches_with_fetch_time(tmp_path):
    from datetime import datetime, timezone
    now = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)

    def fixture(i, when, **status):
        return {"id": str(i), "home": {"id": "1"}, "away": {"id": "2"}, "status": {"utcTime": when, **status}}
    route = "leagues/47/fixtures/premier-league"
    fixtures = {"details": {"selectedSeason": "2026/2027"}, "fixtures": {"allMatches": [
        fixture(1, "2026-10-25T14:00:00Z", started=True, finished=True),  # played
        fixture(2, "2026-10-31T15:00:00Z", started=False),                 # in window
        fixture(3, "2026-11-08T15:00:00Z", started=False),                 # beyond 3 days
        fixture(4, "2026-10-30T19:00:00Z", started=False)]}}               # page says started: skipped
    upcoming = _match(2, finished=False)
    upcoming["general"].update({"started": False, "matchTimeUTCDate": "2026-10-31T15:00:00.000Z"})
    upcoming["content"]["lineup"]["homeTeam"]["unavailable"] = [
        {"id": 7, "name": "Hurt", "unavailability": {"type": "injury", "injuryId": 42,
                                                    "expectedReturn": "Mid November 2026"}}]
    live = _match(4, finished=False)
    live["general"]["started"] = True
    site = FakeSite({route: fixtures, "match/2": upcoming, "match/4": live})
    frame = fm.snapshot_upcoming(3, client=_client(site), out_dir=tmp_path, clock=lambda: now)
    assert frame[["match_id", "person_id", "type", "expected_return"]].values.tolist() == [
        [2, 7, "injury", "Mid November 2026"]]
    assert frame.fetched_at_utc.iloc[0] == "2026-10-29T12:00:00+00:00"
    assert [p.name for p in (tmp_path / "snapshots").rglob("*.json.gz")] == ["20261029T120000Z.json.gz"]
    assert not any(url.endswith(("/match/1.json", "/match/3.json")) for url in site.calls)
    fm.snapshot_upcoming(3, client=_client(site), out_dir=tmp_path, clock=lambda: now)
    assert len(pd.read_csv(tmp_path / "fotmob_unavailable_snapshots.csv")) == 2  # appended, one header
