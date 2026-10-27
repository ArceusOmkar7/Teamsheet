"""Tests for the Transfermarkt fetcher: parsers, euro guard, cache reuse and stop-on-block."""

import json

import pytest

from src.data_collection import transfermarkt_fetcher as tm


def _season_html(n_clubs=20):
    rows = "".join(
        f'<tr><td class="zentriert"><a href="/club-{i}/startseite/verein/{i}/saison_id/2015"></a></td>'
        f'<td class="hauptlink"><a href="/club-{i}/startseite/verein/{i}/saison_id/2015">Club {i}</a>'
        f'<a href="#"></a></td>'
        f'<td><a href="/club-{i}/kader/verein/{i}/saison_id/2015">30</a></td></tr>'
        for i in range(1, n_clubs + 1)
    )
    return f'<table class="items"><thead><tr><th>Club</th></tr></thead><tbody>{rows}</tbody></table>'


SQUAD_HTML = """
<table class="items"><tbody>
<tr><td class="zentriert rueckennummer">1</td>
<td class="posrela"><table class="inline-table">
<tr><td rowspan="2"></td><td class="hauptlink"><a href="/jens-lehmann/profil/spieler/122">Jens Lehmann</a></td></tr>
<tr><td>Goalkeeper</td></tr></table></td>
<td class="zentriert">10/11/1969 (36)</td><td></td></tr>
</tbody></table>
"""

MV_JSON = json.dumps({"list": [
    {"y": 22000000, "mw": "€22M", "datum_mw": "04/10/2004", "verein": "Juventus FC",
     "wappen": "https://img.a.transfermarkt.technology/wappen/profil/506_1402753089.png?lm=1"},
    {"y": 25000000, "mw": "€25M", "datum_mw": "26/01/2005", "verein": "Juventus FC", "wappen": ""},
    {"y": 0, "mw": "-", "datum_mw": "01/07/2023", "verein": "Retired", "wappen": ""},
]})

TH_JSON = json.dumps({"transfers": [
    {"from": {"href": "/ac-milan/transfers/verein/5/saison_id/2023", "clubName": "AC Milan"},
     "to": {"href": "/retired/transfers/verein/123/saison_id/2023", "clubName": "Retired"},
     "date": "01/07/2023", "dateUnformatted": "2023-07-01", "season": "23/24", "fee": "-",
     "upcoming": False, "futureTransfer": 0},
]})


def test_parse_season_page_reads_twenty_clubs_and_squad_paths():
    rows = tm.parse_season_page(_season_html(), 2015)
    assert len(rows) == 20
    assert rows[0] == {"season": 2015, "tm_club_id": 1, "club_name": "Club 1",
                       "squad_path": "/club-1/kader/verein/1/saison_id/2015"}


def test_parse_season_page_rejects_incomplete_league():
    with pytest.raises(ValueError, match="expected 20 clubs"):
        tm.parse_season_page(_season_html(19), 2015)


def test_parse_squad_page_reads_identity_position_and_dob():
    rows = tm.parse_squad_page(SQUAD_HTML, 2005, 11)
    assert rows == [{"season": 2005, "tm_club_id": 11, "tm_player_id": 122, "player_name": "Jens Lehmann",
                     "position": "Goalkeeper", "date_of_birth": "1969-11-10"}]


def test_parse_market_values_keeps_dated_euro_values_and_skips_missing():
    rows = tm.parse_market_values(MV_JSON, 3455)
    assert [(r["date"], r["value_eur"]) for r in rows] == [("2004-10-04", 22000000), ("2005-01-26", 25000000)]
    assert rows[0]["tm_club_id"] == 506 and rows[1]["tm_club_id"] is None


def test_parse_market_values_rejects_non_euro_labels():
    bad = json.dumps({"list": [{"y": 1, "mw": "£1M", "datum_mw": "01/01/2020", "verein": "X"}]})
    with pytest.raises(ValueError, match="non-euro"):
        tm.parse_market_values(bad, 1)


def test_parse_transfers_extracts_club_ids_and_dates():
    (row,) = tm.parse_transfers(TH_JSON, 3455)
    assert (row["date"], row["from_club_id"], row["to_club_id"], row["upcoming"]) == ("2023-07-01", 5, 123, False)


class _Response:
    def __init__(self, status, text="", headers=None):
        self.status_code, self.text, self.headers, self.encoding = status, text, headers or {}, None


class _Session:
    def __init__(self, responses):
        self.responses, self.calls, self.headers = list(responses), [], {}

    def get(self, url, timeout):
        self.calls.append(url)
        return self.responses.pop(0)


def test_cached_fetcher_reuses_cache_without_network(tmp_path):
    session = _Session([_Response(200, MV_JSON)])
    fetcher = tm.CachedFetcher(tmp_path, session=session, sleep=lambda s: None)
    first = fetcher.get("/ceapi/x", "players/mv_1.json", tm.is_json_with("list"))
    second = fetcher.get("/ceapi/x", "players/mv_1.json", tm.is_json_with("list"))
    assert first == second == MV_JSON and len(session.calls) == 1


def test_cached_fetcher_retries_transient_errors(tmp_path):
    session = _Session([_Response(503), _Response(200, MV_JSON)])
    sleeps = []
    fetcher = tm.CachedFetcher(tmp_path, session=session, sleep=sleeps.append)
    assert fetcher.get("/ceapi/x", "mv.json", tm.is_json_with("list")) == MV_JSON
    assert len(session.calls) == 2 and sleeps


def test_cached_fetcher_stops_on_403_and_on_unexpected_page(tmp_path):
    fetcher = tm.CachedFetcher(tmp_path, session=_Session([_Response(403)]), sleep=lambda s: None)
    with pytest.raises(tm.BlockedError):
        fetcher.get("/page", "pages/p.html", tm.is_items_page)
    fetcher = tm.CachedFetcher(tmp_path, session=_Session([_Response(200, "<html>challenge</html>")]),
                               sleep=lambda s: None)
    with pytest.raises(tm.BlockedError):
        fetcher.get("/page", "pages/p.html", tm.is_items_page)
    assert not (tmp_path / "pages" / "p.html").exists()


class _FakeFetcher:
    def __init__(self, calls, blocked_id=None):
        self.calls, self.blocked_id = calls, blocked_id

    def get(self, path, cache_name, is_valid):
        self.calls.append(cache_name)
        if self.blocked_id is not None and str(self.blocked_id) in path:
            raise tm.BlockedError("403")
        return MV_JSON if "marketValue" in path else TH_JSON


def test_player_histories_fetch_only_requested_endpoints(tmp_path):
    calls = []
    frames, failures = tm.fetch_player_histories({"mv": {1}, "th": {2, 3}}, tmp_path, 2,
                                                 lambda: _FakeFetcher(calls))
    assert sorted(calls) == ["players/mv_1.json", "players/th_2.json", "players/th_3.json"]
    assert set(frames["mv"].tm_player_id) == {1} and set(frames["th"].tm_player_id) == {2, 3}
    assert (frames["mv"].source == "scrape").all() and not failures


def test_a_block_on_any_worker_stops_the_run(tmp_path):
    with pytest.raises(tm.BlockedError):
        tm.fetch_player_histories({"mv": set(range(1, 40)), "th": set()}, tmp_path, 4,
                                  lambda: _FakeFetcher([], blocked_id=7))
