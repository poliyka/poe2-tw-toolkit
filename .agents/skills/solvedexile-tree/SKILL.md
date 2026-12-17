---
name: solvedexile-tree
description: 把玩家的 PoE2 角色 build 匯入 Solved Exile 網頁版 build planner（app.solvedexile.com/poe2），並在玩家問怎麼優化天賦時，實際在網站的天賦樹上點出建議節點給他看。Use when someone wants their build shown or edited on Solved Exile, or asks "怎麼點天賦 / 天賦怎麼優化 / 點給我看 / show me the passive tree changes" and a browser tool is available.
---

# 在 Solved Exile 上匯入 build 並點出天賦

Solved Exile（`https://app.solvedexile.com/poe2`）是網頁版的 PoE2 build planner，介面有繁體中文。
它會即時計算 DPS、生命與 EHP，天賦樹畫在一個 `<canvas>` 上。

這個 skill 不綁定任何帳號，任何玩家都能用。

## 先問權限（必做）

這個流程要操作玩家的瀏覽器，而且會寫入玩家在 Solved Exile 的雲端配置庫。開始前先說清楚要做什麼，
並取得同意：

- **使用瀏覽器**：要開啟並操作 app.solvedexile.com。優先用保留玩家登入狀態的瀏覽器工具（例如
  ego-browser）。
- **登入**：如果要用「使用 PATH OF EXILE 登入」，或要存到雲端，請玩家**自己**登入。不要替玩家輸入
  帳號、密碼或驗證碼，也不要替玩家按授權。
- **會改動或遺失資料的操作，每次都要先問**：
  - 對話框「未儲存的變更」出現時，要選哪一個（取消／捨棄／儲存後載入），由玩家決定。
  - 按「儲存」會寫入雲端配置庫，要先問。
  - 「取代此 Build」會覆蓋現有配置；除非玩家明確要求，一律用「新增配置」。

## 1. 取得 build

- 玩家已經給了 PoB code、pobb.in 或 Maxroll 連結、XML，就直接用。
- 沒有的話，先用 `poe2db-character-import` skill 從 poe2db.tw 取得角色的 PoB code。
- 台服匯出的部分底材是中文名稱（例如「鉚釘長靴」）。先依 `poe2db-character-import` 的說明換成英文
  再匯入，否則那件裝備的底材數值會不見。

## 2. 匯入

1. 開啟 `https://app.solvedexile.com/poe2`。第一次開啟會跳出「最新消息」，按「繼續」關閉。
2. 按左上角的配置庫按鈕（`aria-label` 是「配置庫: <目前配置名稱>」），再選「匯入」。快捷鍵是 `Ctrl+I`。
3. 在「貼上 Build」區塊：
   - 選 radio「新增配置」。
   - 把 code 或 XML 貼進 `textarea[aria-label="PoB 匯入代碼"]`。
   - 按「匯入為新 Build」。
4. 如果出現「未儲存的變更」對話框，停下來問玩家要怎麼處理（見上方權限）。
5. 匯入完成時，頁面標題會變成 `Lv.<等級> <主技能> <職業> (<DPS> DPS) — Solved Exile`。

**驗證**：上方「配置統計」列出生命、EHP、抗性。和 `poe2 pob audit` 的數字比對，兩邊應該一致。

### 其他匯入方式

- 「從你的角色開始 → 使用 PATH OF EXILE 登入」：走 GGG 官方 OAuth（`pathofexile.com`），目前只適合國際服
  帳號。由玩家自己登入。
- 「匯入你的建置資料夾」「ZIP 或 XML 檔案」：讀取 Path of Building (PoE2) 的本機 Builds 資料夾。

## 3. 切換主技能

剛匯入時，主技能可能不是玩家實際在用的（例如變成「替死鬼」，DPS 顯示 0）。

- 按「目前技能」（`button[aria-label="目前技能"]`），再從 `[role=option]` 選玩家的主技能。
- 不確定是哪一個就問玩家。

## 4. 決定要點哪些天賦

先用 poe2brain 算出建議，不要憑感覺點：

- 用 `poe2 pob audit --slot <slot> --json` 看抗性、生命和精魂有沒有缺。
- 用 `poe2 pob tree`、`poe2 pob respec` 或 `poe2 pob optimize` 找候選節點。
- 用 `poe2 pob what-if`（MCP：`poe2_pob_what_if`，`apply=false`）逐一比較候選節點，算出 DPS 和 EHP
  的變化。
- 選定要點的節點後，記下它們的**繁中名稱**，例如「思維脈輪」（Chakra of Thought）。網站搜尋用的是
  繁中名稱。

## 5. 在天賦樹上點出節點

天賦樹是 canvas，沒有可以直接點的 DOM 元素。做法是：用搜尋讓網站把目標節點標上紅圈，找出紅圈在
canvas 上的位置，再用滑鼠點下去。

1. 切到「天賦樹」分頁：`button[aria-label="天賦樹"]`。
2. 搜尋節點：
   - 在 `input[placeholder="搜尋節點…"]` 輸入節點名稱後按 Enter。
   - 旁邊會顯示「1 / N」。N 大於 1 時，換用更完整的名稱再搜一次。
3. 如果出現按鈕「搜尋結果超出畫面。顯示最近的結果」，先按它，讓畫面移到目標節點。
4. 找出紅圈的位置：
   - 在頁面裡用 `canvas.getContext('2d').getImageData()` 讀出整張 canvas 的像素。
   - 找紅色像素的連通區塊（r > 200、g < 120、b < 120、r − g > 120）。
   - 目標是**中心是空心**、大小約 32×32 canvas 像素的那一塊，也就是搜尋標記。附近可能有其他紅色發光
     節點，不能直接拿全部紅色像素的平均位置。
5. 換算成 CSS 座標並點擊：
   - `cssX = rect.left + px × rect.width / canvas.width`
   - `cssY = rect.top + py × rect.height / canvas.height`
   - `rect` 取自 `canvas.getBoundingClientRect()`。
   - 用 `page.mouse.click(cssX, cssY)` 點下去。網站會自動配置到該節點的最短路徑。
6. 驗證結果：
   - 「點數 X / Y」增加了路徑所需的點數。
   - 頁面標題的 DPS，以及「配置統計」的生命與 EHP 都會更新。
7. 每個節點重複步驟 2–6。

**範例**（Lv60 潛伏者，毒蛇噬咬）：點「思維脈輪」用掉 5 點（77→82）。DPS 從 2,267 升到 2,500，
EHP 從 1,531 升到 1,679。

## 6. 用綠框／紅框標出改了哪些天賦（必做）

點完之後，一定要讓玩家清楚看到改了哪些節點：**新增的用綠框，移除的用紅框（虛線）**，每個框上標
編號與繁中名稱，左下角放圖例（新增 N 個／移除 N 個）。框是畫在玩家自己分頁上的一層疊加，不會改到
網站本身；重新整理頁面就會消失。

1. **點之前先記下原始配置。** 讀天賦樹元件的 `allocatedNodeIds`：從 `[role=tabpanel] canvas`
   往上找到帶 `__reactFiber` 的元素，沿 fiber 的 `return` 往上，找到 `memoizedProps` 有
   `cameraRef` 與 `allocatedNodeIds` 的元件（目前在第 4 層）。
   - 如果已經點完才想到，可以改用匯入的 PoB XML 中 `<Spec nodes="...">` 當原始配置。
2. **算差異。**
   - 新增 = 現在有、原始沒有；移除 = 原始有、現在沒有。
   - 只比對網站天賦樹上找得到的節點：`window.__seTreeDebug.getNodeTarget(id)` 回傳 `null` 的
     （例如目前畫面沒顯示的昇華節點）要排除，否則會誤判成「移除」。
3. **取得每個節點的名稱與效果。** `getNodeTarget(id)` 會回傳 `name`、`type`、`stats`（英文）。
   繁中名稱用 `poe2 translate "<英文名>" --to zh-TW`，或 `poe2 pob tree --mode search --path-to <id>
   --lang zh-TW`。屬性節點看元件 props 的 `attributeOverrides[id]`（Str／Dex／Int）。
4. **注入疊加層。** 用 `page.evaluate` 執行 `scripts/diff_overlay.js`，參數是
   `{ added: [{id, label}], removed: [{id, label}] }`。
   - 腳本會加上一個 `<style id="p2b-diff-style">`，在天賦樹上方建立 `pointer-events: none` 的圖層，
     每一幀用 `getNodeTarget(id)` 的 `x`、`y` 換算位置，所以玩家平移或縮放時，框會跟著節點走。
   - `getNodeTarget` 回傳的是 **CSS 像素**，不是 canvas 像素。換算係數要用
     `rect.width × devicePixelRatio / canvas.width`；瀏覽器縮放不是 100%（例如 125%）時，
     少乘 `devicePixelRatio` 框就會偏離節點。
   - 再執行一次會先清掉舊的疊加層。
5. **把畫面移到改動的地方並放大。** 把滑鼠移到這些節點的中心，用 `page.mouse.wheel(0, -300)` 放大幾次，
   直到框夠大、標籤不重疊。
6. **截圖給玩家。** 疊加層是 DOM，`canvas.toDataURL` 拍不到，要用整頁截圖（`page.screenshot`）。
   截圖逾時就再試一次。

## 7. 回報結果

- 用表格列出每個節點：編號、繁中／英文名稱、類型、效果；再列出點數、DPS、生命、EHP 的前後數值。
  「歷史」分頁的「與原始配置的差異」可以拿來核對。
- 說明沒點完的點數，以及為什麼。
- 要改回去，按「歷史」分頁裡的「復原」。
- 要不要按「儲存」（`button[aria-label="儲存配置"]`）存進雲端，先問玩家。

## 隱私

PoB code、角色名稱和帳號都只用在這個網站。不要把它們送到其他網站。網站上的「分享」按鈕會產生公開
連結，只有玩家要求時才用。
