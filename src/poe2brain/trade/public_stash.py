# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 lifan-builds. poe2brain; Section 7 attribution terms in ATTRIBUTION.md.
"""Read any account's public stash tabs through the public trade2 index (no login).

GGG's OAuth API has no PoE2 stash endpoint, but items a player puts in a public (premium) stash
tab are indexed by the trade site and can be searched by account name. This works for every
account and realm the trade API serves (international and pathofexile.tw) with no credentials:
only items placed in public tabs are visible.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from poe2brain.config import DEFAULT_LEAGUE, normalize_league_name
from poe2brain.trade.item_parser import strip_wiki_markup
from poe2brain.trade.trade2_client import (
    Trade2Client,
    format_mod_line_display,
    format_parsed_item_for_pob2,
    parse_fetch_item,
)

# Trade2 returns at most this many ids per search; larger stashes are split by category.
SEARCH_RESULT_CAP = 100
TOP_LEVEL_CATEGORIES: tuple[str, ...] = (
    "weapon",
    "armour",
    "accessory",
    "jewel",
    "flask",
    "gem",
    "map",
    "currency",
    "card",
    "sanctum.relic",
)
EQUIPPABLE_RARITIES = frozenset({"normal", "magic", "rare", "unique"})
_ACCOUNT_RE = re.compile(r"^[^\s#]{2,}(#\d{3,5})?$")


def normalize_account_name(account: str) -> str:
    """Validate a GGG account name (`Name#1234`; the discriminator is optional)."""
    clean = (account or "").strip()
    if not _ACCOUNT_RE.match(clean):
        raise ValueError(
            f"Invalid account name {account!r}: pass the PoE account name, e.g. 'Exile#1234' "
            "(shown on your profile page and in trade listings)."
        )
    return clean


def account_query(account: str, *, category: str | None = None) -> dict[str, Any]:
    filters: dict[str, Any] = {"trade_filters": {"filters": {"account": {"input": account}}}}
    if category:
        filters["type_filters"] = {"filters": {"category": {"option": category}}}
    return {"query": {"status": {"option": "any"}, "filters": filters}}


def _search_ids(
    client: Trade2Client, account: str, league: str, category: str | None
) -> tuple[str, list[str], int, str]:
    res = client.search(account_query(account, category=category), league=league)
    return res.id, list(res.result), int(res.total), res.trade_url


def collect_account_rows(
    client: Trade2Client,
    account: str,
    *,
    league: str = DEFAULT_LEAGUE,
    max_items: int = 300,
) -> dict[str, Any]:
    """Search and fetch every indexed item of `account` (split by category above 100 items)."""
    league = normalize_league_name(league)
    qid, ids, total, trade_url = _search_ids(client, account, league, None)
    batches: list[tuple[str, list[str]]] = [(qid, ids)]
    truncated = False
    if total > len(ids):
        batches = []
        for category in TOP_LEVEL_CATEGORIES:
            cat_qid, cat_ids, cat_total, _ = _search_ids(client, account, league, category)
            truncated = truncated or cat_total > len(cat_ids)
            if cat_ids:
                batches.append((cat_qid, cat_ids))
    rows: list[Mapping[str, Any]] = []
    seen: set[str] = set()
    for batch_qid, batch_ids in batches:
        fresh = [i for i in batch_ids if i not in seen][: max(0, max_items - len(rows))]
        seen.update(fresh)
        if fresh:
            rows.extend(client.fetch(fresh, query_id=batch_qid))
        if len(rows) >= max_items:
            truncated = truncated or total > len(rows)
            break
    return {
        "league": league,
        "total_indexed": total,
        "rows": rows,
        "truncated": truncated or len(rows) < total,
        "trade_url": trade_url,
    }


def _price(listing: Mapping[str, Any], rates: Mapping[str, float]) -> dict[str, Any]:
    price = listing.get("price") if isinstance(listing.get("price"), Mapping) else {}
    amount = price.get("amount")
    currency = str(price.get("currency") or "").lower() or None
    unit = rates.get(currency or "")
    return {
        "price_amount": amount,
        "price_currency": currency,
        "price_exalted": round(float(amount) * unit, 2)
        if isinstance(amount, (int, float)) and unit
        else None,
        "price_note": price.get("type"),
    }


def parse_stash_row(
    client: Trade2Client, row: Mapping[str, Any], rates: Mapping[str, float]
) -> dict[str, Any] | None:
    item = row.get("item")
    listing = row.get("listing")
    if not isinstance(item, Mapping) or not isinstance(listing, Mapping):
        return None
    local_name = strip_wiki_markup(str(item.get("name") or "")).strip() or None
    local_base = strip_wiki_markup(str(item.get("baseType") or item.get("typeLine") or "")).strip()
    english, untranslated = client.english_item(item)
    parsed = parse_fetch_item(english)
    stash = listing.get("stash") if isinstance(listing.get("stash"), Mapping) else {}
    entry: dict[str, Any] = {
        "listing_id": str(row.get("id") or ""),
        "tab": stash.get("name"),
        "x": stash.get("x"),
        "y": stash.get("y"),
        "item_name": parsed.name,
        "base_type": parsed.base_type,
        "rarity": parsed.rarity.value,
        "item_level": parsed.item_level,
        "corrupted": parsed.corrupted,
        "stack_size": item.get("stackSize"),
        "mod_lines": [format_mod_line_display(m) for m in parsed.mods],
        "pob_item_text": format_parsed_item_for_pob2(parsed, item_obj=english),
        **_price(listing, rates),
    }
    if untranslated is not None:
        entry["localized_item_name"] = local_name
        entry["localized_base_type"] = local_base or None
        entry["untranslated_mod_count"] = untranslated
    return entry


def build_public_stash(
    account: str,
    *,
    league: str = DEFAULT_LEAGUE,
    client: Trade2Client | None = None,
    max_items: int = 300,
) -> dict[str, Any]:
    """List an account's public stash items grouped by tab (English item text for PoB2)."""
    account = normalize_account_name(account)
    client = client or Trade2Client()
    collected = collect_account_rows(client, account, league=league, max_items=max_items)
    try:
        rates, _ = client._resolve_currency_rates(collected["league"])
    except Exception:  # noqa: BLE001 - prices stay raw when economy data is unavailable
        rates = {}
    items = [
        parsed
        for row in collected["rows"]
        if (parsed := parse_stash_row(client, row, rates)) is not None
    ]
    tabs: dict[str, list[dict[str, Any]]] = {}
    for entry in items:
        tabs.setdefault(str(entry.get("tab") or "?"), []).append(entry)
    for tab_items in tabs.values():
        tab_items.sort(key=lambda e: (e.get("y") or 0, e.get("x") or 0))
    result: dict[str, Any] = {
        "account": account,
        "league": collected["league"],
        "realm_trade_site": client.web_base_url,
        "total_indexed": collected["total_indexed"],
        "item_count": len(items),
        "truncated": collected["truncated"],
        "trade_url": collected["trade_url"],
        "tabs": [{"name": name, "items": tab_items} for name, tab_items in tabs.items()],
    }
    if not items:
        result["hint"] = (
            "No indexed items. Only items in a public stash tab are visible: make a premium tab "
            "public with a price note (e.g. an unrealistically high '~price' so nothing sells), "
            "wait about a minute for the trade index, then retry. Do not use a merchant tab "
            "unless you want the items sold."
        )
    return result


def equippable_entries(result: Mapping[str, Any]) -> Sequence[dict[str, Any]]:
    return [
        entry
        for tab in result.get("tabs", [])
        for entry in tab.get("items", [])
        if entry.get("rarity") in EQUIPPABLE_RARITIES and entry.get("pob_item_text")
    ]
