# Changelog

## [0.9.0-tw.2](https://github.com/poliyka/poe2-tw-toolkit/compare/v0.9.0-tw.1...v0.9.0-tw.2) - 2026-12-17

### 新增

- **Agent skill `solvedexile-tree`**（`.agents/skills/solvedexile-tree/SKILL.md`，#2）
  - 把玩家的 PoB build 匯入 Solved Exile 網頁版 build planner（`app.solvedexile.com/poe2`）。
    一律用「新增配置」，不覆蓋玩家現有的配置。
  - 先用 poe2brain 算出建議天賦，再到網站天賦樹上搜尋並實際點出節點，網站會自動配好路徑。
  - 點完後用疊加層標出改動：新增的天賦畫**綠框**，移除的畫**紅色虛線框**，附編號、繁中名稱與圖例。
    框的位置跟著網站的天賦樹鏡頭更新，平移或縮放時會跟著節點走；只存在於玩家自己的分頁，
    重新整理就會消失（`scripts/diff_overlay.js`）。
  - 回報每個節點的名稱、效果與點數，以及 DPS、生命、EHP 的前後數值。
  - 使用瀏覽器、登入、捨棄未儲存的編輯、儲存到雲端或取代配置之前，都會先徵得玩家同意。

### 已知限制

- 畫框與點節點依賴 Solved Exile 網頁內部的 `__seTreeDebug` 函式和頁面結構。網站改版時，這些步驟
  可能需要調整。
- 比對新增／移除時，只看網站天賦樹上找得到的節點；畫面上沒顯示的昇華節點不列入。

## [0.9.0-tw.1](https://github.com/poliyka/poe2-tw-toolkit/compare/da01c71...v0.9.0-tw.1) - 2026-12-17

**poe2-tw-toolkit** 的第一個版本。本專案是修改版分支，Based on poe2brain by lifan-builds
(https://github.com/lifan-builds/poe2brain)，以上游 `main` 的
[`da01c71`](https://github.com/lifan-builds/poe2brain/commit/da01c71) 為基礎，包含上游在
v0.9.0 之後的更新（#40–#44）。

### 新增

- **台服支援（`pathofexile.tw`）**
  - 用 `poe2 init tw`（`poe2_init("tw")`）切換到台服，輸出預設為繁體中文。
  - Trade2 搜尋、取得物品、通貨兌換、預填連結與網頁網址都改用 `pathofexile.tw`。
  - 聯盟名稱會在英文與台服 ID 之間自動對應，例如 Conquerors of Wraeclast ↔ 瓦爾克拉斯征服者。
  - 查詢中的底材與傳奇名稱會轉成繁中；台服索引不接受的名稱會略過。
  - `pathofexile.tw` 與 GGG 官方站點共用速率限制，且不走國服鏡像。
- **台服掛單繁中轉英文**
  - 依每條詞綴的交易屬性 ID，以及物品屬性和需求的類型 ID，把台服掛單轉成英文物品資料。
    PoB2 和英文詞綴比對因此能評估台服掛單，`trade upgrades` 也能用。
  - `TradeListing` 新增 `localized_item_name`、`localized_base_type` 與
    `untranslated_mod_count` 欄位。
  - 在國際服貼上中文物品名稱時，會先轉成英文再搜尋。
- **台服與國際服同時查價**
  - 使用 `poe2 trade check --realms both`（或 `--realms tw,international`），也可以在
    `poe2_price_check` 傳入 `realms`。
  - 兩邊各用自己的客戶端與聯盟查價；一邊失敗不影響另一邊。
  - 結果會標出哪一邊比較便宜，以及價差倍數。
- **讀取任何帳號的公開倉庫**
  - 使用 `poe2 trade public-stash "<帳號#1234>"`，或新的 MCP 工具 `poe2_public_stash`。
  - 透過 Trade2 索引讀取公開倉庫頁，不需要登入，也不需要 `POESESSID`。GGG 官方 API
    沒有 PoE2 倉庫端點。
  - 物品依倉庫頁分組，附英文 PoB2 物品文字與標價。
  - 超過搜尋上限 100 筆時，會自動依物品分類分批查詢。
  - 加上 `--slot <pob_slot>`，會用 PoB2 的 DPS 與 EHP 變化，把可裝備的物品依已載入的 build
    排出提升幅度。
- **Agent skill `poe2db-character-import`**
  （`.agents/skills/poe2db-character-import/SKILL.md`）
  - 透過 poe2db.tw 匯入玩家自己的台服或國際服角色。玩家自行登入後，agent 會同步角色、
    讀取 PoB code，再載入 PoB2。

### 變更

- 完整 MCP 設定檔的工具從 64 個增為 65 個，CLI 指令從 146 個增為 147 個。
- README 加上修改版分支聲明，並保留 [ATTRIBUTION.md](ATTRIBUTION.md) 要求的原作者署名。

### 已知限制

- 沒有交易屬性 ID 的傳奇效果會保留繁中原文，並計入 `untranslated_mod_count`。
- 公開倉庫查詢只看得到公開且有標價的倉庫頁。
- 和 build 主技能不同類型的武器，在 `public-stash --slot` 中可能顯示 DPS -100%。
- 跨服比價時，兩邊都用國際服匯率換算。

## [0.9.0](https://github.com/lifan-builds/poe2brain/compare/v0.8.0...v0.9.0) - 2026-12-16

- **Trade2 shopping carts and reliable buy links (#33, #26)** — `poe2 trade picks --verify-pins` marks a link verified only when Trade2 returns the intended listing as the sole exact match (`pinned_match_count == 1`). With `--from-build`, `--joint-cart` tests multi-slot upgrades together in PoB2, tries alternatives and warns about unsafe equip orders. Use `--max-req-level` and base or mod exclusions to avoid unusable gear. Rare jewels use whole-word scoring, and `--socket-budget` ranks affordable Runes and Soul Cores for Alva’s exchange. Fixed rare names causing HTTP 400 (“加载搜索失败”), removed the hardcoded `sale_type` that hid Instant Buyout listings and restored affix filters on CN and international upgrade links.
- **Hidden mechanics and bug discovery (#27, #31, #38)** — The Layer 1 Mechanics Interaction Graph (MIG) feeds five generators (M1–M5) and a scanner for effects PoB2 may fail to parse. The 12-case blind benchmark scored 0.854 Recall@20 and 0.000 Noise@20, with 12/12 cases invariant under renaming. `poe2 discover run --live` scanned the full local database in 1.28 s (best of three runs, top 25), checking slot limits, weapon sets and skill requirements.
- **PoE2 1.0 data and upstream sync (#35, #37, #24, #29)** — Restored modifiers for 62 of 68 blank uniques, reducing the blank share from 12.88% to 1.14%, and added 113 Act 5 spectres. Search the passive tree offline, match supports to individual sub-skills with the RPN matcher or reverse the lookup with `--by`. `poe2 ninja anomalies` finds unusual pairings using only local or user-supplied records to respect GGG’s terms of service. The CN ladder hint now explains how to switch to the international realm. Updated PathOfBuilding-PoE2 to `bad4982d1e` and retired the local Fox Idol workaround in favor of [upstream #2827](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/pull/2827).
- **In-game exports, build imports and audits (#28, #36, #25, #23)** — `.build` round trips preserve `VariantOverride` choices and weapon-set labels, and exports warn when skills exceed the nine base slots. Added poe.ninja passive heatmaps, a PoB2 trap detector and nine 1.0 audit checks. `poe2 pob eval-xml` uses `BuildService.ephemeral_slot()` for one-off evaluations. Import d2core.com planner links or read guides with `poe2 pob notes` without starting PoB2. Thanks to @hharkins for opt-in named death tracking with `poe2 pob hc-audit --character`.
- **Faster CI and simpler MCP tooling (#30, #32, #34)** — Added an Ubuntu fast gate, parallelized tests with pytest-xdist and cached PoB2 and Rust builds. Windows CI test time fell from [30m 39s](https://github.com/lifan-builds/poe2brain/actions/runs/49717770375) to [10m 44s](https://github.com/lifan-builds/poe2brain/actions/runs/49716697798), about a 3× speedup. Removed the MCP compatibility proxy, full-catalog size limits and static name scans. Release builds now check source headers.

## [0.8.0](https://github.com/lifan-builds/poe2brain/compare/v0.7.1...v0.8.0) - 2026-12-15

- **Trade2 automated stat-per-price value ranking & Top-K curated buy picks (#22):** Added `poe2 trade picks` and `--curate --top-k` across `poe2 trade search`/`link`/`upgrades` (plus `curate`, `top_k`, and `shopping_list` in `poe2_trade_link` and `poe2_find_upgrades`). Scores all modifier layers (`runeMods`, `enchantMods`, and sockets), runs dual-pass candidate collection under budget, outputs exact 1-item account-pinned `buy_url` links with threshold fallback URLs, and supports multi-slot bundle shopping lists.
- **Softcore Trade mechanical sleeper scanner & PoB2 combo-blind-spot alerts (#21):** Added `poe2 wiki sleepers` / `poe2_scan_sleepers` to rank multiplicative patch deltas, alt-quality scaling, 2-skill ground/ailment combos, and accessible Softcore Trade enabler uniques. Build audits now surface `sheet_dps_unreliable` and `unmodeled_combo_factors` while keeping `EffectiveDPS` faithful to PoB2, `poe2 pob tree --mode weapon-set` compares single-weapon dual Weapon Set I/II configurations, and ascendancy meta rankings expose `lv90_to_all_ratio` (`90+/All` ladder climb ratio) backed by a frozen 1.0 sleeper regression gate.
- **PoE2 1.0 `Client.txt` `[SCENE]` zone tracking (#20):** Parse PoE2 1.0 `[SCENE] Set Source [<zone>]` transitions (ignoring startup `(unknown)`, `(null)`, and `Act N` placeholders) across campaign status, overlay polling, and HC audit session logs. Thanks to `@hharkins`.
- **PoE2 1.0 compatibility & parity fixes (#18):** Support WeGame 1.0 `QuestFlagRewardPassive*` quest hashes without double-deducting fixed rewards, Master at Arms weapon-set passive allocation, PoE2DB Weapon Set 3 export, and multi-desecrated unique modifiers.

## [0.7.1](https://github.com/lifan-builds/poe2brain/compare/v0.7.0...v0.7.1)

- Compare copied CN and international Trade2 offers offline with `poe2 trade import-text` or `poe2_parse_item` with a build slot. See PoB2 DPS and EHP changes alongside the original asking prices.
- Plan Conquerors marks and tier upgrades. Fracture transfers require explicit opt-in.
- Prefilled international weighted Trade2 links explain how to sort by Sum. Explicit price sorting and CN links stay unchanged.

## [0.7.0](https://github.com/lifan-builds/poe2brain/compare/v0.6.1...v0.7.0)

- **Lazy MCP discovery** cuts the default tool list by 83%. Start with six tools and use `poe2_module` to discover the rest.
- **PoE2 1.0** runs on PoB2 v0.26.0 (`3d6df1a`). Passive search, ranking and what-if calculations respect Oracle’s `unlockConstraint` and active variants.
- **Crafting** gains a dynamic programming planner and optional Rust `craft_core` acceleration for source installs.
- **Trade upgrades** prioritize power within budget. Multi-category searches default to offline links and Trade2 requests respect shared cooldowns.
- **CN Trade2** parses Chinese item text and generates pre-filled Tencent search links without querying international prices.
- **Campaign rewards** cover Acts 5 and 6, bringing the total to 28 rewards, 100 Spirit and 24 weapon set passive points.
- **Support checks** use `poe2 pob supports --check-support "Rapid Casting II" --check-only` to skip full rankings, with a sub-50 ms median on a warm local daemon.

## [0.6.1](https://github.com/lifan-builds/poe2brain/compare/v0.6.0...v0.6.1)

- Resolve all 27 ascendancies by their Simplified and Traditional Chinese names in build
  questions. 万兵之主, 萬兵之主 and 武器大师 lead to Master at Arms and its passive nodes.
- Keep the requested Duelist or Shadow ascendancy when selecting a loot filter preset.

## [0.6.0](https://github.com/lifan-builds/poe2brain/compare/v0.5.1...v0.6.0)

- Improve PoB2 imports and correct Ward and Blood Price calculations after checking
  16 live Conquerors of Wraeclast 1.0 characters. Consolidate shared code across
  scripts and source, removing 388 production lines net.
- Check live prices for currencies, uniques by roll and key crafting bases by item level.
  Sync Exiled Exchange 2 to `dc2a099`.
- Generate a custom `.filter` for your build at any of NeverSink 1.0.0a’s seven strictness levels.
- Plan upgrades within a budget, evaluate items copied with Ctrl+C and compare
  expected crafting costs with live 1.0 listings.
- Preserve incomplete WeGame skill links and resolve triggered gems (#305).
  Refresh Chinese Trade2 stat and item names (#302).

## [0.5.1](https://github.com/lifan-builds/poe2brain/compare/v0.5.0...v0.5.1)

- Update PoB2 to [`868135ae`](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/commit/868135ae474ee4014a32e3bd6a4a1d7a6e1ad4e9).
  Fix skill selection, alternate starts, WeGame imports and calculations for bolts, casts and traps.
- Keep the target ascendancy in every leveling plan, including Act 1 with no points spent.
  Clarify which poisons Acidic Concoction refreshes and flag single-stack DPS comparisons.
- Refresh Chinese Trade2 names, Timeless Conqueror searches and weighted trade links.
- Correct mixed crafting weights and add Trap, Quiver and Sceptre recipes.
  Cover Forgemarks, Bloodmarks, Resistance Fluxes and [Hotfix 7](https://pathofexile2.com/community/post/4505).
- Reduce MCP discovery and default JSON sizes, speed up CLI startup and reuse unchanged PoB2 reads.

## [0.5.0](https://github.com/lifan-builds/poe2brain/compare/v0.4.2...v0.5.0)

This release targets Path of Exile 2 **1.0.0, Conquerors of Wraeclast**.
It bundles SQLite data from client 1.0.0.2 and pins Path of Building 2 to
[`3a815eba`](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/commit/3a815eba6c5cf38433e148e19cd2fc90b2a5112b).

### Game data and calculations

- Load the native `1_0` passive tree and preserve the older `0_5` tree for saved builds.
  The updated data includes per-level skill stats, keystone text, uniques, crafting
  currencies and the 1.0 item filter rules.
- Equip Basket, Clay, Clockwork and Masterwork Traps and calculate their damage in PoB2.
  Fix Pain Attunement, Exposure, Sorcery Ward, Instruments of Power, the quality cap,
  Palm of the Dreamer, Original Sin and Radiant Grief calculations.
- Search mechanic text and tags again. The patch history covers the December 11
  addendum and Hotfixes 1–6, including Rupture's rename to Compound Fracture,
  Armour Explosion, Shroud and Igniferis. Build audits flag effects PoB2 still
  cannot model, including Shroud's nonlethal damage rule.
- Attribute hit and damage-over-time modifiers to damage types the skill actually
  deals, including elemental modifiers in DPS breakdowns (#16).

### Build planning and imports

- Import Pastebin links, Warband and WeGame builds. Preserve explicit quest state
  and apply fixed campaign rewards once. Compare three weapon sets, Spirit pools,
  additional charm slots, tree specs and item sets.
- Edit gem levels, quality and supports, find connected respecs, solve for minimum
  rolls and rank uniques. Gear scores show the contribution of individual modifiers.
  Compare combat presets, boss readiness, map clear and defensive layers.
- Inspect incomplete poe.ninja exports and keep utility and zero-damage skill groups
  out of DPS rankings. Compare peer builds and follow leveling and campaign routes,
  plan Atlas passives and review deaths from local logs.
- Save named checkpoints, sync slots through a folder or Git with conflict detection,
  and export versioned guides. The local web workbench supports recalculation, undo,
  export and an optional assistant using your own provider key.

### Trade2, crafting and economy

- Use dedicated equipment, gem, socket, quality and requirement filters in
  `trade search`, `trade link` and MCP. Combine AND, COUNT, NOT and WEIGHT groups.
  Twelve new presets bring the total to 32. Run `poe2 trade link --list-presets`
  to see them all.
- Keep the rolled stat requirements in Sekhema relic links, including reduced
  Merchant Prices.
- Use `--from-build` to measure slot weights in PoB2, account for missing
  resistances and Spirit, and apply character requirements. Explicit weights
  and bounds take priority. The prefilled link keeps the exact weighted query
  when the public API can only sample candidates.
- Compare stat rolls, PoB2 gains and value per Exalted under a price cap.
  Include unfinished items with estimated finishing costs or generate vendor
  search patterns from a build.
- Practice crafts step by step, evaluate orb outcomes in PoB2 and preserve
  Desecrated targets. Track stash changes, replay historical prices, inspect
  rate limits and compare currency exchange chains.

### CLI, MCP and setup

- Add a Claude Desktop `.mcpb` bundle and four MCP prompts for build reviews,
  league starters, gear upgrades and craft plans. Compact tool schemas for
  both the full and core profiles.
- Look up Russian, Korean and Japanese entity names, search official patch notes,
  compare pasted guides and inspect local performance logs with `poe2 perf`.
- Fix the PoB2 pin reported by `poe2 version --json` (#10). Decode Windows
  updater output as UTF-8 when the game realm is unset (#12). Reject missing
  output option values before they can consume `--dry-run`.
- Distinguish unavailable league data from malformed exchange responses in
  upstream health checks (#13).
