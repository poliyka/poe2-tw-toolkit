# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 lifan-builds. poe2brain; Section 7 attribution terms in ATTRIBUTION.md.
"""Taiwan realm (台服, pathofexile.tw): same trade2 API and stat ids, zh-TW league ids."""

from __future__ import annotations

import json
from urllib.parse import unquote

import httpx
import pytest
from typer.testing import CliRunner

from poe2brain.cli import app
from poe2brain.cli._fast_common import _fast_game_realm, _fast_preferred_lang
from poe2brain.config import (
    GGG_TRADE2_BASE_URL,
    TW_LEAGUE,
    TW_TRADE2_BASE_URL,
    GameRealm,
    get_game_realm,
    get_preferred_language,
    get_trade2_base_url,
    trade_league,
    tw_trade_league,
)
from poe2brain.http import GGGRateLimiter, Poe2HttpClient, _is_ggg_url
from poe2brain.mcp import knowledge_tools
from poe2brain.pob.bootstrap import _candidate_github_urls
from poe2brain.trade.link_builder import (
    build_exchange_trade_url,
    build_prefilled_trade_url,
    is_valid_trade2_url,
)
from poe2brain.trade.trade2_client import Trade2Client
from poe2brain.trade.tw_realm import build_tw_item_index, localize_tw_query


@pytest.fixture
def tw_realm(tmp_path, monkeypatch):
    monkeypatch.setenv("POE2BRAIN_CACHE_DIR", str(tmp_path))
    monkeypatch.delenv("POE2_REALM", raising=False)
    monkeypatch.delenv("POE2BRAIN_LANG", raising=False)
    monkeypatch.delenv("POE2BRAIN_GITHUB_MIRROR", raising=False)
    knowledge_tools.poe2_init(GameRealm.TW)
    return tmp_path


def test_cli_init_tw_persists_realm_and_defaults_to_traditional_chinese(tmp_path, monkeypatch):
    monkeypatch.setenv("POE2BRAIN_CACHE_DIR", str(tmp_path))
    monkeypatch.delenv("POE2_REALM", raising=False)
    monkeypatch.delenv("POE2BRAIN_LANG", raising=False)
    result = CliRunner().invoke(app, ["init", "tw", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["game_realm"] == "tw"
    assert get_game_realm() == GameRealm.TW
    assert get_preferred_language() == "zh-TW"
    assert _fast_game_realm() == "tw"
    assert _fast_preferred_lang() == "zh-TW"


@pytest.mark.parametrize(
    ("league", "expected"),
    [
        ("Conquerors of Wraeclast", TW_LEAGUE),
        ("sc", TW_LEAGUE),
        ("HC", f"專家模式 {TW_LEAGUE}"),
        ("HC Conquerors of Wraeclast", f"專家模式 {TW_LEAGUE}"),
        ("Standard", "標準模式"),
        ("Hardcore", "專家模式"),
        (TW_LEAGUE, TW_LEAGUE),
        ("專家模式", "專家模式"),
        (f"專家模式 {TW_LEAGUE}", f"專家模式 {TW_LEAGUE}"),
        ("某個未來賽季", "某個未來賽季"),
    ],
)
def test_tw_league_mapping(league, expected):
    assert tw_trade_league(league) == expected


def test_tw_league_mapping_rejects_unknown_english_league():
    with pytest.raises(ValueError, match="台服市集"):
        tw_trade_league("Some Old League")


def test_trade_league_and_web_links_target_pathofexile_tw(tw_realm):
    assert trade_league("Conquerors of Wraeclast") == TW_LEAGUE
    assert get_trade2_base_url() == TW_TRADE2_BASE_URL
    search_url = build_prefilled_trade_url(
        "Conquerors of Wraeclast", {"query": {"status": {"option": "online"}}}
    )
    assert search_url.startswith("https://pathofexile.tw/trade2/search/poe2/")
    assert TW_LEAGUE in unquote(search_url)
    exchange_url = build_exchange_trade_url("Standard", query_id="abc")
    assert unquote(exchange_url) == "https://pathofexile.tw/trade2/exchange/poe2/標準模式/abc"
    assert is_valid_trade2_url(search_url)
    assert is_valid_trade2_url(exchange_url)
    assert not is_valid_trade2_url("https://pathofexile.tw/forum/view-thread/1")


def test_international_realm_is_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("POE2BRAIN_CACHE_DIR", str(tmp_path))
    monkeypatch.delenv("POE2_REALM", raising=False)
    knowledge_tools.poe2_init(GameRealm.INTERNATIONAL)
    assert get_trade2_base_url() == GGG_TRADE2_BASE_URL
    assert trade_league("Conquerors of Wraeclast") == "Conquerors of Wraeclast"
    url = build_prefilled_trade_url("Standard", {"query": {}})
    assert url.startswith("https://www.pathofexile.com/trade2/search/poe2/Standard?q=")
    client = Trade2Client(http_client=Poe2HttpClient(rate_limiter=GGGRateLimiter()))
    assert client.base_url == GGG_TRADE2_BASE_URL
    assert client.data_base_url == GGG_TRADE2_BASE_URL
    assert not client.is_tw


def test_tw_client_searches_taiwan_but_reads_english_stat_tables(tw_realm):
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        path = request.url.path
        if path.endswith("/data/stats"):
            return httpx.Response(200, json={"result": [{"id": "pseudo", "entries": []}]})
        if path.endswith("/data/leagues"):
            return httpx.Response(200, json={"result": [{"id": TW_LEAGUE, "realm": "poe2"}]})
        if path.endswith("/data/items"):
            return httpx.Response(200, json={"result": []})
        if "/search/poe2/" in path:
            return httpx.Response(200, json={"id": "q1", "result": ["a", "b"], "total": 2})
        if "/exchange/poe2/" in path:
            return httpx.Response(200, json={"id": "x1", "result": {}, "total": 0})
        return httpx.Response(404, json={})

    http = Poe2HttpClient(
        sync_transport=httpx.MockTransport(handler), rate_limiter=GGGRateLimiter()
    )
    client = Trade2Client(http_client=http, cache_dir=tw_realm / "trade2_cache")
    assert client.is_tw
    assert client.base_url == TW_TRADE2_BASE_URL
    assert client.data_base_url == GGG_TRADE2_BASE_URL

    client.get_static_data("stats")
    client.get_data_leagues()
    resp = client.search(
        {"query": {"status": {"option": "online"}}}, league="Conquerors of Wraeclast"
    )
    client.exchange(["exalted"], ["divine"], league="Standard")

    assert seen[0] == f"{GGG_TRADE2_BASE_URL}/data/stats"
    assert seen[1] == f"{TW_TRADE2_BASE_URL}/data/leagues"
    # Before the first search the client loads pathofexile.tw's zh-TW item names.
    assert seen[2] == f"{TW_TRADE2_BASE_URL}/data/items"
    assert unquote(seen[3]) == f"{TW_TRADE2_BASE_URL}/search/poe2/{TW_LEAGUE}"
    assert unquote(seen[4]) == f"{TW_TRADE2_BASE_URL}/exchange/poe2/標準模式"
    assert resp.total == 2
    assert unquote(resp.trade_url) == f"https://pathofexile.tw/trade2/search/poe2/{TW_LEAGUE}/q1"


def test_pathofexile_tw_is_rate_limited_as_a_ggg_host():
    assert _is_ggg_url("https://pathofexile.tw/api/trade2/search/poe2/x")
    assert _is_ggg_url("https://www.pathofexile.tw/api/trade2/fetch/a")
    assert not _is_ggg_url("https://pathofexile.tw.evil.example/api")


def test_tw_realm_never_prefers_cn_mirrors(tw_realm):
    raw = "https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/archive/x.zip"
    urls = _candidate_github_urls(raw, cn=get_game_realm() == GameRealm.CN)
    assert urls[0] == raw


TW_ITEMS = [
    {
        "id": "accessory",
        "entries": [
            {"type": "紅玉戒指"},
            {
                "type": "金光戒指",
                "text": "貪慾之記 金光戒指",
                "name": "貪慾之記",
                "flags": {"unique": True},
            },
        ],
    }
]


def test_localize_tw_query_translates_base_type_and_unique_name():
    types, names, learned = build_tw_item_index(TW_ITEMS)
    out = localize_tw_query(
        {"type": "Ruby Ring", "name": "Andvarius", "stats": []},
        tw_types=types,
        tw_names=names,
        learned_types=learned,
    )
    assert out == {"type": "紅玉戒指", "name": "貪慾之記", "stats": []}
    option_form = localize_tw_query(
        {"type": {"option": "Ruby Ring", "discriminator": "x"}}, tw_types=types, tw_names=names
    )
    assert option_form["type"] == {"option": "紅玉戒指", "discriminator": "x"}
    assert learned.get("Gold Ring") == "金光戒指"


def test_localize_tw_query_drops_names_taiwan_would_reject():
    types, names, learned = build_tw_item_index(TW_ITEMS)
    out = localize_tw_query(
        {"type": "Not A Real Base", "filters": {}}, tw_types=types, tw_names=names
    )
    assert "type" not in out
    # Offline (no TW tables): unresolved names are kept for the web UI to handle.
    assert localize_tw_query({"type": "Not A Real Base"}) == {"type": "Not A Real Base"}


def _tw_listing(league: str) -> dict:
    return {
        "id": "abc",
        "listing": {
            "price": {"type": "~price", "amount": 5, "currency": "divine"},
            "fee": 100,
            "account": {"name": "seller", "online": {"league": league}},
        },
        "item": {
            "league": league,
            "rarity": "Rare",
            "name": "暴怒 圓環",
            "typeLine": "紅玉戒指",
            "baseType": "紅玉戒指",
            "ilvl": 80,
            "frameType": 2,
        },
    }


def test_tw_listings_tagged_with_zh_tw_league_are_kept(tw_realm):
    client = Trade2Client(http_client=Poe2HttpClient(rate_limiter=GGGRateLimiter()))
    rates = {"exalted": 1.0, "divine": 200.0}
    kept = client.parse_listing(
        _tw_listing(TW_LEAGUE), league="Conquerors of Wraeclast", currency_rates=rates
    )
    assert kept is not None and kept.price_exalted == 1000.0
    other = client.parse_listing(
        _tw_listing("標準模式"), league="Conquerors of Wraeclast", currency_rates=rates
    )
    assert other is None


def test_tw_search_body_sends_zh_tw_base_type(tw_realm):
    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/data/items"):
            return httpx.Response(200, json={"result": TW_ITEMS})
        if "/search/poe2/" in request.url.path:
            bodies.append(json.loads(request.content))
            return httpx.Response(200, json={"id": "q", "result": [], "total": 0})
        return httpx.Response(404, json={})

    http = Poe2HttpClient(
        sync_transport=httpx.MockTransport(handler), rate_limiter=GGGRateLimiter()
    )
    client = Trade2Client(http_client=http, cache_dir=tw_realm / "trade2_cache")
    client.search({"query": {"type": "Ruby Ring"}}, league="Standard")
    assert bodies[0]["query"]["type"] == "紅玉戒指"
