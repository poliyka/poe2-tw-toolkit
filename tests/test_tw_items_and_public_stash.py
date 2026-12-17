# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 lifan-builds. poe2brain; Section 7 attribution terms in ATTRIBUTION.md.
"""zh-TW listing translation, cross-realm price checks and public stash lookup."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from poe2brain.config import TW_TRADE2_BASE_URL, GameRealm, get_game_realm
from poe2brain.mcp import trade_tools
from poe2brain.trade import public_stash
from poe2brain.trade.trade2_client import Trade2Client
from poe2brain.trade.tw_realm import (
    TwItemTranslator,
    localize_english_query,
    strip_tw_markup,
    translate_stat_line,
)

EN_STATS = {
    "explicit.stat_3299347043": "# to maximum Life",
    "explicit.stat_3372524247": "#% to Fire Resistance",
    "implicit.stat_3372524247": "#% to Fire Resistance",
    "explicit.stat_1940865751": "Adds # to # Physical Damage (Local)",
    "explicit.stat_1836676211": "#% increased Flask Charges gained",
}
TW_DAGGER: dict[str, Any] = {
    "name": "毀滅 渴望",
    "typeLine": "詛咒之刃",
    "baseType": "詛咒之刃",
    "rarity": "Rare",
    "ilvl": 74,
    "league": "瓦爾克拉斯征服者",
    "properties": [
        {"name": "[Dagger|匕首]", "values": [], "type": 109},
        {"name": "[Physical|物理]傷害", "values": [["20 到 42", 0]], "type": 9},
        {"name": "每秒攻擊次數", "values": [["1.80", 0]], "type": 13},
    ],
    "requirements": [
        {"name": "等級", "values": [["67", 0]], "type": 62},
        {"name": "[Dexterity|敏捷]", "values": [["78", 0]], "type": 64},
    ],
    "implicitMods": [
        {"description": "+27%[Resistances|火焰抗性]", "hash": "stat.implicit.stat_3372524247"}
    ],
    "explicitMods": [
        {"description": "附加6至9[Physical|物理]傷害", "hash": "stat.explicit.stat_1940865751"},
        {"description": "+24最大生命", "hash": "stat.explicit.stat_3299347043"},
        {"description": "減少13%藥劑充能獲取", "hash": "stat.explicit.stat_1836676211"},
        {"description": "某個沒有屬性編號的詞綴", "hash": ""},
    ],
}


def _translator() -> TwItemTranslator:
    return TwItemTranslator(
        EN_STATS, zh_bases={"詛咒之刃": "Hexed Blade"}, zh_uniques={"發光蟲群": "Glowswarm"}
    )


@pytest.mark.parametrize(
    ("zh", "template", "expected"),
    [
        ("+24最大生命", "+# to maximum Life", "+24 to maximum Life"),
        ("+24最大生命", "# to maximum Life", "+24 to maximum Life"),
        (
            "增加54%魔力回復率",
            "#% increased Mana Regeneration Rate",
            "54% increased Mana Regeneration Rate",
        ),
        (
            "減少13%藥劑充能使用",
            "#% increased Flask Charges used",
            "13% reduced Flask Charges used",
        ),
        (
            "[Attack|攻擊]附加6至9[Physical|物理]傷害",
            "Adds # to # Physical Damage to Attacks",
            "Adds 6 to 9 Physical Damage to Attacks",
        ),
        ("+51命中值", "+# to Accuracy Rating (Local)", "+51 to Accuracy Rating"),
    ],
)
def test_translate_stat_line(zh, template, expected):
    assert translate_stat_line(zh, template) == expected


def test_translate_stat_line_rejects_mismatched_numbers():
    assert translate_stat_line("攻擊附加6至9物理傷害", "+# to maximum Life") is None


def test_strip_tw_markup():
    assert strip_tw_markup("+27%[Resistances|火焰抗性] [Life]") == "+27%火焰抗性 Life"


def test_tw_item_translator_rewrites_mods_properties_and_names():
    english, misses = _translator().translate(TW_DAGGER)
    assert misses == 1  # the mod without a stat id stays zh-TW
    assert english["baseType"] == english["typeLine"] == "Hexed Blade"
    assert english["name"] == "毀滅 渴望"  # rare names have no English form
    descs = [m["description"] for m in english["implicitMods"] + english["explicitMods"]]
    assert descs[:4] == [
        "+27% to Fire Resistance",
        "Adds 6 to 9 Physical Damage",
        "+24 to maximum Life",
        "13% reduced Flask Charges gained",
    ]
    props = {p["name"]: p["values"] for p in english["properties"]}
    assert props["Physical Damage"] == [["20-42", 0]]
    assert "Attacks per Second" in props
    assert [r["name"] for r in english["requirements"]] == ["Level", "Dex"]
    assert TW_DAGGER["baseType"] == "詛咒之刃"  # input left untouched


def test_tw_listing_parses_to_english_pob_text(tmp_path, monkeypatch):
    monkeypatch.setenv("POE2BRAIN_CACHE_DIR", str(tmp_path))
    client = Trade2Client(base_url=TW_TRADE2_BASE_URL)
    client._tw_translator = _translator()
    row = {
        "id": "abc",
        "item": TW_DAGGER,
        "listing": {"price": {"amount": 2, "currency": "exalted"}, "account": {"name": "X#1"}},
    }
    listing = client.parse_listing(
        row, league="Conquerors of Wraeclast", currency_rates={"exalted": 1.0}
    )
    assert listing is not None
    assert listing.base_type == "Hexed Blade"
    assert listing.localized_base_type == "詛咒之刃"
    assert listing.untranslated_mod_count == 1
    assert listing.required_level == 67
    assert listing.physical_dps == pytest.approx(31.0 * 1.8, rel=0.01)
    assert "+24 to maximum Life" in (listing.pob_item_text or "")
    client.close()


def test_international_listing_is_not_translated(tmp_path, monkeypatch):
    monkeypatch.setenv("POE2BRAIN_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("POE2_REALM", "international")
    client = Trade2Client()
    item = {"name": "", "typeLine": "Ruby Ring", "baseType": "Ruby Ring", "rarity": "Rare"}
    assert client.english_item(item) == (item, None)
    client.close()


def test_localize_english_query_translates_chinese_names_for_ggg():
    out = localize_english_query({"type": "紅玉戒指", "name": {"option": "發光蟲群"}, "x": 1})
    assert out["type"] == "Ruby Ring"
    assert out["name"] == {"option": "Glowswarm"}
    assert out["x"] == 1
    assert localize_english_query({"type": "Ruby Ring"}) == {"type": "Ruby Ring"}


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("both", (GameRealm.TW, GameRealm.INTERNATIONAL)),
        ("tw,international", (GameRealm.TW, GameRealm.INTERNATIONAL)),
        (["international"], (GameRealm.INTERNATIONAL,)),
        (None, ()),
        ("", ()),
    ],
)
def test_parse_price_realms(raw, expected):
    assert trade_tools.parse_price_realms(raw) == expected


@pytest.mark.parametrize("raw", ["cn", "mars"])
def test_parse_price_realms_rejects_cn_and_unknown(raw):
    with pytest.raises(ValueError):
        trade_tools.parse_price_realms(raw)


def test_price_check_across_realms_uses_each_market(tmp_path, monkeypatch):
    monkeypatch.setenv("POE2BRAIN_CACHE_DIR", str(tmp_path))
    seen: list[tuple[GameRealm | None, str]] = []

    def fake_price_check(self, item_text, **kwargs):
        realm = get_game_realm()
        seen.append((realm, self._trade2.base_url))
        if realm == GameRealm.INTERNATIONAL:
            raise RuntimeError("market down")
        return SimpleNamespace(
            model_dump=lambda mode="json": {
                "trade_url": "https://pathofexile.tw/trade2/search/poe2/x",
                "total_matches": 4,
                "estimated_exalted": 90.0,
                "estimated_divine": 0.4,
                "distribution": {"securable_median_exalted": 80.0},
                "listings": [{"price_amount": 1, "price_currency": "divine", "price_exalted": 225}],
            }
        )

    monkeypatch.setattr("poe2brain.trade.advisor.TradeAdvisor.price_check_item", fake_price_check)
    out = trade_tools.execute_price_check(
        "Rarity: Rare\nRuby Ring",
        league="Conquerors of Wraeclast",
        roll_tolerance=0.9,
        securable_only=True,
        slot=None,
        realms="both",
    )
    assert [r for r, _ in seen] == [GameRealm.TW, GameRealm.INTERNATIONAL]
    assert seen[0][1] == TW_TRADE2_BASE_URL
    assert "pathofexile.com" in seen[1][1]
    assert out["realms"]["tw"]["estimated_exalted"] == 90.0
    assert out["realms"]["tw"]["cheapest_listings"][0]["price"] == "1 divine"
    assert out["realms"]["international"]["error"] == "market down"
    assert out["comparison"]["estimated_exalted"] == {"tw": 90.0}


class FakeStashClient:
    web_base_url = "https://pathofexile.tw/trade2/search/poe2"

    def __init__(self, totals: dict[str | None, int]) -> None:
        self.totals = totals
        self.searches: list[str | None] = []

    def search(self, body, league):
        cat = body["query"]["filters"].get("type_filters", {}).get("filters", {}).get("category")
        key = cat["option"] if cat else None
        assert body["query"]["filters"]["trade_filters"]["filters"]["account"]["input"]
        self.searches.append(key)
        total = self.totals.get(key, 0)
        ids = [f"{key}-{i}" for i in range(min(total, public_stash.SEARCH_RESULT_CAP))]
        return SimpleNamespace(id=f"q-{key}", result=ids, total=total, trade_url="url")

    def fetch(self, ids, query_id=None):
        return [
            {
                "id": i,
                "item": {
                    "name": "",
                    "typeLine": "Ruby Ring",
                    "baseType": "Ruby Ring",
                    "rarity": "Rare",
                    "explicitMods": ["+20 to maximum Life"],
                },
                "listing": {
                    "stash": {"name": "Sell", "x": n % 12, "y": n // 12},
                    "price": {"amount": 2, "currency": "exalted", "type": "~price"},
                },
            }
            for n, i in enumerate(ids)
        ]

    def english_item(self, item):
        return item, None

    def _resolve_currency_rates(self, league):
        return {"exalted": 1.0}, None


def test_public_stash_groups_items_by_tab():
    client = FakeStashClient({None: 3})
    out = public_stash.build_public_stash("Exile#1234", client=client)
    assert client.searches == [None]
    assert out["item_count"] == 3 and not out["truncated"]
    tab = out["tabs"][0]
    assert tab["name"] == "Sell" and len(tab["items"]) == 3
    first = tab["items"][0]
    assert first["base_type"] == "Ruby Ring"
    assert first["price_exalted"] == 2.0
    assert "+20 to maximum Life" in first["pob_item_text"]
    assert len(public_stash.equippable_entries(out)) == 3


def test_public_stash_splits_large_stashes_by_category():
    client = FakeStashClient({None: 150, "armour": 60, "accessory": 90})
    out = public_stash.build_public_stash("Exile#1234", client=client, max_items=500)
    assert client.searches[0] is None
    assert set(client.searches[1:]) == set(public_stash.TOP_LEVEL_CATEGORIES)
    assert out["item_count"] == 150
    assert out["total_indexed"] == 150


def test_public_stash_respects_max_items():
    client = FakeStashClient({None: 40})
    out = public_stash.build_public_stash("Exile#1234", client=client, max_items=10)
    assert out["item_count"] == 10 and out["truncated"]


def test_public_stash_empty_account_explains_public_tabs():
    out = public_stash.build_public_stash("Exile", client=FakeStashClient({}))
    assert out["item_count"] == 0
    assert "public" in out["hint"]


@pytest.mark.parametrize("bad", ["", " ", "a", "has space#12", "x#ab"])
def test_public_stash_rejects_invalid_account_names(bad):
    with pytest.raises(ValueError):
        public_stash.normalize_account_name(bad)
