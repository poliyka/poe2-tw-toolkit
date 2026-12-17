# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 lifan-builds. poe2brain; Section 7 attribution terms in ATTRIBUTION.md.
"""Taiwan realm (台服, pathofexile.tw) trade query localization.

pathofexile.tw runs GGG's trade2 API with the same stat/filter ids as the international realm,
but item base types and unique names in queries must be the Traditional Chinese (zh-TW) names:
`"type": "Ruby Ring"` is rejected with "Unknown item base type", `"type": "紅玉戒指"` works.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from typing import Any


def _localize_name(value: str, category: str) -> str | None:
    from poe2brain.i18n.resolver import resolve_entity

    return resolve_entity(value, category=category, target_locale="zh-TW")


def build_tw_item_index(
    tw_items: list[Mapping[str, Any]],
) -> tuple[set[str], set[str], dict[str, str]]:
    """Return (zh-TW base types, zh-TW unique names, en->zh-TW base types learned from uniques)."""
    from poe2brain.i18n.catalog import get_locale_catalog

    types: set[str] = set()
    names: set[str] = set()
    unique_bases_tw: dict[str, str] = {}
    for group in tw_items:
        for entry in group.get("entries", []):
            if not isinstance(entry, Mapping):
                continue
            if t := entry.get("type"):
                types.add(str(t))
            if n := entry.get("name"):
                names.add(str(n))
                if t:
                    unique_bases_tw[str(n)] = str(t)
    # A unique's English base is known offline; its zh-TW base comes from the TW item table.
    learned: dict[str, str] = {}
    try:
        catalog = get_locale_catalog()
        uniques_tw = catalog.en_to_locale.get("zh-TW", {}).get("unique", {})
        uniques_by_name = catalog.uniques_by_name
    except Exception:  # noqa: BLE001 - catalog is optional enrichment
        return types, names, learned
    for en_unique, en_base in uniques_by_name.items():
        tw_unique = uniques_tw.get(en_unique)
        tw_base = unique_bases_tw.get(tw_unique or "")
        if tw_base and isinstance(en_base, str):
            learned.setdefault(en_base, tw_base)
    return types, names, learned


def _translate(
    value: Any,
    category: str,
    known: Collection[str] | None,
    learned: Mapping[str, str] | None = None,
) -> Any:
    """Translate a str or {"option": str, ...} query value; None means drop the filter."""
    if isinstance(value, Mapping):
        option = value.get("option")
        if not isinstance(option, str):
            return value
        translated = _translate(option, category, known, learned)
        return None if translated is None else {**value, "option": translated}
    if not isinstance(value, str) or not value.strip():
        return value
    if known is not None and value in known:
        return value
    candidates = [_localize_name(value, category)]
    if learned:
        candidates.append(learned.get(value))
    for cand in candidates:
        if cand and (known is None or cand in known):
            return cand
    # No name pathofexile.tw accepts: drop the filter (the category/stat filters still apply)
    # rather than sending an English name the server rejects with HTTP 400.
    return None if known is not None else value


def localize_tw_query(
    query: Mapping[str, Any],
    *,
    tw_types: Collection[str] | None = None,
    tw_names: Collection[str] | None = None,
    learned_types: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Translate `type`/`name` in a trade2 `query` object to pathofexile.tw zh-TW names.

    With the live TW item tables (`tw_types`/`tw_names`), names the server would reject are
    dropped instead; without them (offline web links) unresolved names are kept as-is.
    """
    result = dict(query)
    for key, category, known, learned in (
        ("type", "base_item", tw_types, learned_types),
        ("name", "unique", tw_names, None),
    ):
        if key not in result:
            continue
        translated = _translate(result[key], category, known, learned)
        if translated is None:
            result.pop(key)
        else:
            result[key] = translated
    return result


# --- zh-TW listing -> English item JSON -------------------------------------------------------
#
# pathofexile.tw returns item text in zh-TW only, but every mod carries its trade stat id
# (`hash`) and every property/requirement a numeric `type`. Those ids are shared with the
# international realm, so a listing can be rewritten into English with the international stat
# templates: PoB2 and the English mod matchers can then read Taiwan listings.

_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_MARKUP_RE = re.compile(r"\[([^|\]]*)\|([^\]]*)\]|\[([^\]|]*)\]")
_NUM_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")
_MOD_FIELDS = (
    "enchantMods",
    "corruptedMods",
    "runeMods",
    "implicitMods",
    "fracturedMods",
    "explicitMods",
    "desecratedMods",
    "craftedMods",
)
# Trade2 property/requirement `type` ids (identical on pathofexile.com and pathofexile.tw).
_PROPERTY_NAMES: dict[int, str] = {
    5: "Level",
    6: "Quality",
    9: "Physical Damage",
    10: "Elemental Damage",
    11: "Chaos Damage",
    12: "Critical Hit Chance",
    13: "Attacks per Second",
    15: "Block chance",
    16: "Armour",
    17: "Evasion Rating",
    18: "Energy Shield",
    25: "Spirit",
    97: "Reload Time",
}
_REQUIREMENT_NAMES: dict[int, str] = {62: "Level", 63: "Str", 64: "Dex", 65: "Int"}


def strip_tw_markup(text: str) -> str:
    """`[Resistances|火焰抗性]` -> `火焰抗性`; `[Life]` -> `Life`."""
    return _MARKUP_RE.sub(lambda m: m.group(2) if m.group(1) is not None else m.group(3), text)


def translate_stat_line(zh_text: str, en_template: str) -> str | None:
    """Fill an English trade stat template (`+#% to Fire Resistance`) with the zh-TW numbers.

    Returns None when the numbers cannot be matched one-to-one with the `#` placeholders.
    """
    clean = strip_tw_markup(zh_text)
    nums = _NUM_RE.findall(clean)
    if en_template.count("#") != len(nums):
        return None
    # Trade templates tag local weapon/armour stats; item text never shows the tag.
    text = en_template.removesuffix(" (Local)")
    if "減少" in clean and "increased" in text:
        text = text.replace("increased", "reduced")
        nums = [n.lstrip("+-") for n in nums]
    elif "增加" in clean and "reduced" in text:
        text = text.replace("reduced", "increased")
    for num in nums:
        # Templates carry their own sign for "+#"; avoid "++5".
        idx = text.index("#")
        if idx > 0 and text[idx - 1] in "+-" and num[:1] in "+-":
            num = num[1:]
        text = text.replace("#", num, 1)
    return text


class TwItemTranslator:
    """Rewrite pathofexile.tw (zh-TW) trade2 item JSON into English item JSON."""

    def __init__(
        self,
        en_stats: Mapping[str, str],
        *,
        zh_bases: Mapping[str, str] | None = None,
        zh_uniques: Mapping[str, str] | None = None,
    ) -> None:
        self.en_stats = dict(en_stats)
        self.zh_bases = dict(zh_bases or {})
        self.zh_uniques = dict(zh_uniques or {})

    @classmethod
    def from_stats_payload(cls, stats_groups: list[Mapping[str, Any]]) -> TwItemTranslator:
        """Build from the international `/data/stats` result plus the offline i18n catalog."""
        en_stats: dict[str, str] = {}
        for group in stats_groups:
            for entry in group.get("entries", []) if isinstance(group, Mapping) else []:
                if isinstance(entry, Mapping) and entry.get("id") and entry.get("text"):
                    en_stats[str(entry["id"])] = str(entry["text"])
        zh_bases: dict[str, str] = {}
        zh_uniques: dict[str, str] = {}
        try:
            from poe2brain.i18n.catalog import get_locale_catalog

            tables = get_locale_catalog().en_to_locale.get("zh-TW", {})
            zh_bases = {zh: en for en, zh in tables.get("base_item", {}).items()}
            zh_uniques = {zh: en for en, zh in tables.get("unique", {}).items()}
        except Exception:  # noqa: BLE001 - catalog is optional enrichment
            pass
        return cls(en_stats, zh_bases=zh_bases, zh_uniques=zh_uniques)

    def _mod(self, entry: Any) -> tuple[Any, bool]:
        if not isinstance(entry, Mapping):
            return entry, False
        desc = str(entry.get("description") or "")
        if not _CJK_RE.search(strip_tw_markup(desc)):
            return entry, True
        stat_id = str(entry.get("hash") or "").removeprefix("stat.")
        template = self.en_stats.get(stat_id)
        english = translate_stat_line(desc, template) if template else None
        if english is None:
            return entry, False
        return {**entry, "description": english}, True

    def _props(self, raw: Any, names: Mapping[int, str]) -> Any:
        if not isinstance(raw, list):
            return raw
        out = []
        for prop in raw:
            if not isinstance(prop, Mapping):
                out.append(prop)
                continue
            new = dict(prop)
            ptype = prop.get("type")
            if isinstance(ptype, int) and ptype in names:
                new["name"] = names[ptype]
            vals = prop.get("values")
            if isinstance(vals, list):
                # "9 到 49" -> "9-49"; "20（最高等級）" keeps its leading number.
                new["values"] = [
                    [str(v[0]).replace(" 到 ", "-").replace("到", "-"), *v[1:]]
                    if isinstance(v, list) and v
                    else v
                    for v in vals
                ]
            out.append(new)
        return out

    def translate(self, item: Mapping[str, Any]) -> tuple[dict[str, Any], int]:
        """Return (English item JSON, number of mod lines left untranslated)."""
        out = dict(item)
        misses = 0
        base = strip_tw_markup(str(item.get("baseType") or item.get("typeLine") or ""))
        if en_base := self.zh_bases.get(base):
            out["baseType"] = en_base
            out["typeLine"] = en_base
        name = strip_tw_markup(str(item.get("name") or ""))
        if en_name := self.zh_uniques.get(name):
            out["name"] = en_name
        for field in _MOD_FIELDS:
            mods = item.get(field)
            if not isinstance(mods, list):
                continue
            new_mods = []
            for entry in mods:
                new, ok = self._mod(entry)
                misses += 0 if ok else 1
                new_mods.append(new)
            out[field] = new_mods
        if "properties" in item:
            out["properties"] = self._props(item["properties"], _PROPERTY_NAMES)
        if "requirements" in item:
            out["requirements"] = self._props(item["requirements"], _REQUIREMENT_NAMES)
        return out, misses


def localize_english_query(query: Mapping[str, Any]) -> dict[str, Any]:
    """Translate Chinese `type`/`name` values to English for the international/CN-free realms."""
    result = dict(query)
    for key, category in (("type", "base_item"), ("name", "unique")):
        value = result.get(key)
        option = value.get("option") if isinstance(value, Mapping) else value
        if not isinstance(option, str) or not _CJK_RE.search(option):
            continue
        from poe2brain.i18n.resolver import resolve_entity

        english = resolve_entity(option, category=category, target_locale="en")
        if not english or _CJK_RE.search(english):
            result.pop(key)
            continue
        result[key] = {**value, "option": english} if isinstance(value, Mapping) else english
    return result
