---
marp: true
theme: uncover
class: invert
paginate: true
size: 16:9
header: '研究 Webwright 的三種路徑 · 內部分享'
style: |
  section { font-size: 24px; text-align: left; justify-content: flex-start !important; align-items: flex-start !important; padding-top: 50px; }
  section > h1, section > h2, section > h3, section > p, section > ul, section > ol, section > blockquote, section > pre, section > table { text-align: left; margin-left: 0 !important; margin-right: 0 !important; }
  section:not(.lead) ul, section:not(.lead) ol, section:not(.lead) pre, section:not(.lead) table, section:not(.lead) blockquote { margin-left: 0 !important; margin-right: 0 !important; text-align: left; }
  section:not(.lead) pre, section:not(.lead) marp-pre { width: 90% !important; margin-left: 0 !important; margin-right: 0 !important; box-sizing: border-box !important; }
  section:not(.lead) pre > code, section:not(.lead) marp-pre > code { margin: 0 !important; min-width: 0 !important; width: 100% !important; box-sizing: border-box !important; }
  section > h1:first-child, section > h2:first-child, section > h3:first-child { margin-top: 0; }
  section.lead { text-align: center; justify-content: center !important; align-items: center !important; padding-top: 0; }
  section.lead h1, section.lead h2, section.lead p { text-align: center; }
  section.lead h1 { font-size: 56px; }
  section.lead h2 { font-size: 32px; color: #eee; font-weight: normal; }
  h1 { font-size: 36px; }
  h2 { font-size: 28px; }
  code { font-size: 0.85em; }
  pre code { font-size: 18px; line-height: 1.35; }
  table { font-size: 20px; }
  th { background: #2a2a2a; }
  .small { font-size: 18px; color: #eee; }
  .twocol { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5em; text-align: left; }
  .todo { color: #f59e0b; font-style: italic; }
---

<!--
Build commands (run from project root):
  npx @marp-team/marp-cli@latest slides/deck.md --allow-local-files            # → deck.html
  npx @marp-team/marp-cli@latest slides/deck.md --pdf  --allow-local-files     # → deck.pdf
  npx @marp-team/marp-cli@latest slides/deck.md --pptx --allow-local-files     # → deck.pptx
-->


<!-- _class: lead invert -->

# 研究 Webwright 的三種方式

## Google NotebookLM · Claude Code · 公司內網 Codex

<br>

讀書會分享 · 2026-06-23

---

## 利用三種方式來理解工具

1. **NotebookLM** — 快速取得技術內容，先建一張地圖
2. **Webwright Claude Code** — 自己機器親手跑範例
3. **內網 Codex + 專案** — 受限環境下再做一次當對照組，做一個行內的範例

<br>

> 不是三選一，是同一個目標從三個角度切。最後會比較三條路各自的收穫 / 限制。

---

<!-- _class: lead invert -->

# Act 1

## 用 NotebookLM 先建一張地圖

---

## 為什麼從 NotebookLM 起手

- **動機**：**快速取得技術內容** — Webwright 是新項目，想快速了解技術
- **做了什麼**：把 Webwright 相關 source（repo / 介紹文章）丟進 NotebookLM，請它**「給前端工程師」**整理一份介紹
- **這一步的目標**：先有一張地圖知道這工具長什麼樣 / 哪些詞要查 / 哪些 claim 要驗

<br>

> NotebookLM 產出的圖片的 PDF：`slides/Webwright_Terminal_Native_AI_Agent.pdf`（14 頁）

---

## NotebookLM 幫我抓出的 4 個重點

1. **Terminal-Native Web Agent framework** — 給 LLM 終端機，讓它直接寫並執行瀏覽器自動化腳本，而非一步步預測 DOM 動作
2. **底層 Playwright（不是 Puppeteer）** — auto-waiting + dynamic locators，能對應 React / Vue 動態渲染、非同步加載
3. **Code-as-Action** — 用結構化 Python script 取代「截圖 + 點 pixel 座標」 → 抗 UI 變動、產物可參數化重用（類 RPA）
4. **Benchmarks** — Online-Mind2Web **86.7%** / Odysseys **60.1%**（遠超傳統視覺點擊 agent）

---

## NotebookLM 的收穫

- **速度** — 幾分鐘從得到技術摘要，可以問答方式有基礎了解
- **產物可直接分享** — PDF / slide 可以直接分享
- **降低 onboarding 門檻** — 先知道技術內容

---

## 限制 — 為什麼還不夠

- **不能跑 code** — 4 個重點沒一個被它實際驗證過，全是文本內推論
- **引用要 cross-check** — 模型版本、benchmark 數字、套件名稱都要自己回 source 確認（會看到偶爾的 hallucination）
- **沒有實戰細節** — 不會告訴你「為什麼要用 Firefox 不用 Chromium」這類踩過才知道的事
- **沒有可重用產出物** — 看完之後手上沒有任何「我多了一個工具」的成果

<br>

> 地圖有了，但地圖不是路 — 得自己走一次 → **Act 2**

---

<!-- _class: lead invert -->

# Act 2

## 自己用 Claude Code plugin 跑一次

---

## Act 2 要回答的 4 個問題

1. **Webwright 是什麼**，跟 Claude Code 工具流怎麼搭？
2. 直接叫 Claude **用 prompt 寫 Playwright** ⇄ 用 **Webwright skill**，差在哪？
3. Skill 內建兩種模式 **`/webwright:run` ⇄ `/webwright:craft`**，怎麼選？
4. **什麼情況值得用、什麼情況 overkill？**

<br>

> 結論先講：技術棧零差別（都是 Playwright + Python），差別在**紀律、可重現性、稽核軌跡**。

---

## Webwright 是什麼

Microsoft 開源的 **browser-agent framework**（[github.com/microsoft/webwright](https://github.com/microsoft/webwright)）

**核心想法**：與其讓 LLM 一步一步預測 DOM 動作，不如讓他**直接寫整支 Playwright 腳本**驅動瀏覽器 → 步數少、錯誤少、可重複執行。

**Claude Code adaptation**：

- 安裝為 plugin：`/plugin marketplace add microsoft/Webwright`
- 把 Webwright 原本要呼叫 OpenAI 的兩個工具（`image_qa`、`self_reflection`）**換成 Claude 自己用 `Read` 看 PNG + 對照 plan.md 驗證**
- **不需要 API key**

提供三個 skill：`webwright:webwright`、`webwright:run`、`webwright:craft`

---

<!-- _class: lead invert -->

# 同樣的 Playwright，不同的紀律

純 prompt 路徑 vs 用 Webwright skill

---

## 純 prompt vs Webwright skill — 八面向對照

| 面向 | 純 prompt | 用 Webwright skill |
|---|---|---|
| 規劃 | 直接寫 code，邊跑邊改 | 強制先寫 `plan.md`，列出可驗證的 Critical Points |
| 驗證 | 「script 沒崩 → 應該成功」 | 每個 CP 配 PNG/log，逐張 `Read` 確認 |
| 失敗處理 | 在原檔 patch | 新開 `run_<N+1>/`，保留所有嘗試 |
| 瀏覽器預設 | Chromium / viewport 隨意 | Firefox（避 Akamai TLS 指紋）/ 1280×1800 / 禁 `full_page` |
| 排序語意防呆 | 「搜 cheapest 看排序最上面」可能會過 | 必須用站內 sort/filter 控制 |
| 可重用契約 | 你說做 CLI 他包個 argparse，細節各異 | `/webwright:craft` 有明確契約 |
| 產物 | 一份 `.py`，可能沒 log 沒截圖 | `plan.md` + `run_<N>/` 完整 audit trail |
| 跨 session 一致性 | 各 session 各異 | 結構固定 |

---

## Skill 路徑的固定產物結構

```
outputs/<task_id>/
├─ plan.md                                     # CP 清單 + 驗證契約
├─ screenshots/                                # 探索階段截圖
└─ final_runs/
   ├─ run_1/
   │  ├─ final_script.py
   │  ├─ final_script_log.txt                  # 每步一行 + FINAL_RESPONSE
   │  └─ screenshots/final_execution_*.png     # 每個 CP 對應一張
   └─ run_2/                                   # 若 run_1 沒過、修完重跑
```

<br>

**重點**：失敗的 run 不會被覆蓋。`run_<N>` 永遠是一次乾淨的執行紀錄 → **任何決策都可被審計**。

---

<!-- _class: lead invert -->

# 兩種模式：`/webwright:run` vs `/webwright:craft`

我們各跑了一次，拿真實 code 對照

---

## Run 模式：一次性查詢，值寫死

**任務**：查 SEA→JFK 來回，2026-08-15 出 / 2026-08-20 回

**腳本特性**：所有參數 hardcode 進原始碼

- **日期 + 星期**綁進 regex — 換日期就抓不到按鈕
- **機場全名**綁進字串 — 換航線要改原始碼四處

<br>

**結果**：Alaska 7:00 AM – 3:29 PM 直飛 · **$501 round trip**

> 重跑只能查同樣的 SEA→JFK 同樣日期 — 換航線整支要重寫

---

## Run 模式：截圖證據

<div class="twocol">
<div>

**日期選取**（CP4 / CP5）

`final_execution_9_return_2026_08_20_picked.png` 顯示 Aug 15→20 範圍被框選

![h:380](../outputs/sea_jfk_flights/final_runs/run_1/screenshots/final_execution_9_return_2026_08_20_picked.png)

</div>
<div>

**結果頁**（CP6 / CP7）

`final_execution_12_best_top_result.png` — 路線 + 日期 + 「Best」排序的頂端結果

![h:380](../outputs/sea_jfk_flights/final_runs/run_1/screenshots/final_execution_12_best_top_result.png)

</div>
</div>

---

## Craft 模式：同一支腳本，包成可重複用的 CLI

**任務**：LAX→SFO 來回，depart June 7 / return June 14（年份沒給）

**改造重點**

- 原本 hardcoded 的 regex → **從 ISO 日期動態生成**
- 機場全名字串 → 改用 **IATA 三碼**當參數，內部組 regex
- argparse 包成 CLI；沒給參數時走 default（next-occurrence + 行事曆 horizon cap）

<br>

**呼叫範例**

```bash
search_google_flights.py --origin SEA --destination JFK \
    --depart 2026-08-15 --return 2026-08-20
```

---

## Craft 契約：不只是「外面包 argparse」

| 面向 | run | craft |
|---|---|---|
| 函式包裝 | `async def main()` | 命名函式 `search_<domain>(arg, …)` |
| Docstring | 不要求 | **必要**：Google-style，含 `Args:` / `Returns:` |
| 進入點 | top-level `asyncio.run(main())` | 只在 `if __name__ == "__main__":` 啟動 |
| Import-safety | 不要求 | **必要**：另一個 process 載入時不能啟 browser |
| 日誌起始行 | `step 1 …` | **必要**：`step 0 params: <name>=<value> …` |
| `plan.md` | 只要 `# Critical Points` | 還要 `# Parameters` 表 |
| 完成條件 | CP 全勾 | + 不帶參數可重現 + import-safe smoke + 印 `--help` |

→ Craft 等於把單一檔案改造成 <strong>「可被 import 來用 + 可獨立執行」雙模組件</strong>

---

## Craft 模式踩到的實戰陷阱

任務值寫死時看不出來、改成 CLI 餵動態 default 才會炸：

<div class="twocol">
<div>

**陷阱 1**：日期超出 Google Flights 行事曆 11 個月窗口

`today = 2026-06-09` → natural `next June 7` = **2027-06-07** → 行事曆最遠到 May 2027 → 點不到

→ default 加 `today + 320 days` 的 cap，超過就把窗口往左滑(→ `2027-04-18`）

</div>
<div>

**陷阱 2**：行事曆只 render 鄰近月份，遠日期要 lazy load

→ 寫 `_click_calendar_date()` helper：找不到就把 grid 往下捲 800px，重試

![h:340](../outputs/google_flights_cli/final_runs/run_1/screenshots/final_execution_8_departure_2027-04-18_picked.png)

</div>
</div>

<br>

**啟示**：one-shot 不會遇到的 edge case，CLI 化才會浮現 → 這也是 skill 的價值之一

---

## Craft 模式：同一支腳本，兩種使用

<div class="twocol">
<div>

**不帶參數**（走 default）

- origin = LAX、destination = SFO
- 自動算下個 April 18-25
- → **Delta · $227 round trip**

</div>
<div>

**帶參數**（重現 Run 模式查詢）

- `--origin SEA --destination JFK`
- `--depart 2026-08-15 --return 2026-08-20`
- → **Alaska · $501 round trip**

</div>
</div>

<br>

> 從「one query」擴成「整個 search space 的工具」 — 任務範圍質變

---

## 環境需求

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install firefox
```

`requirements.txt`：

```text
playwright==1.60.0
httpx==0.28.1
pydantic==2.13.4
```

**幾個容易誤會的點**：

- 為什麼用 **Firefox 不是 Chromium**？→ 有些網站（cars.com 之類）會用 TLS/HTTP2 指紋擋 Chromium，回 `ERR_HTTP2_PROTOCOL_ERROR`。Firefox 沒這問題。
- **不需要 OpenAI / Anthropic API key**（Claude Code adaptation 把 image_qa / self_reflection 換成 native `Read` + reasoning）
- 換不同任務 / 切 run↔craft **都不會新增套件**

---

## 何時值得用、何時是 overkill

<div class="twocol">
<div>

### Overkill 🪨

- 「打開這個 URL 截個圖給我看」
- 「重現我這個 bug」
- 一次性、流程短、不需要稽核
- 已經有 working script、只想小改 selector

→ 直接叫 Claude 一行 heredoc 跑 Playwright 即可

</div>
<div>

### 收穫 ✅

- 任務有**多重 constraint**，容易「漏勾一項但聲稱成功」
  - 例：過濾 BMW + 4 門 + 紅色 + 10 萬以下
- 之後會回來看「當初到底有沒有真的做到 X」
- 想把這個任務變成**可重複用的工具**（→ craft）
- 不想每次都自己決定截圖放哪、瀏覽器用哪個

</div>
</div>

---

# Act 2 take-away

Skill **不是讓 Claude 變聰明**——他用的是同一個腦袋、同一個 Playwright。

Skill 是**讓 Claude 變有紀律**：強迫事先寫計畫、事後拿證據驗證、檔案放固定位置、踩過的坑寫進 reference 給下次用。

<br>

| 用法 | 路徑 |
|---|---|
| 偶爾跑個 web 任務、結果對就好 | 純 prompt 夠用 |
| 要變例行工具（會回來、會審計、會做成 CLI） | Skill 的契約成本值得 |

---

## 但這是在行外網路的 Mac 上⋯

- Webwright skill 跑在個人的Mac上，環境不受限制（裝什麼套件、開哪個瀏覽器、用哪個 LLM 都自由）
- **公司內網工作環境完全不同**：受限的 LLM 接口、有限的網路出口、合規與資料分級
- 同樣的「研究 Webwright + 自動化 web 任務」流程，在內網能不能複製？
- 我們有 **Codex** 可以當 driver — 用它配合既有專案再跑一次當對照組

<br>

> → **Act 3**

---

<!-- _class: lead invert -->

# Act 3

## 內網 Codex + 專案的對照組

---

## 在內網裝 Webwright

**Webwright on Codex = Codex × Playwright 的瀏覽器自動化能力**

讓 Codex 能開網頁、搜尋、填表、截圖，並產出**可重跑的 Python script**。

**適合的內網場景**

- 前端 smoke test
- UI workflow 探索
- 重複性瀏覽器操作（手跑很煩、但又不到正式 E2E 規格的事）

--- 

**plugin vs skill**

- 一開始照 Act 2 使用 plugin marketplace 安裝 → Codex Enterprise 版的 `/plugins` surface 不完全可以使用 → 改走 **skill 呼叫**

- 公司的Codex 在Desktop App或 CLI的 Codex TUI 都沒有看到 plugins 選項。在CLI的 `Codex Plugin list` 指令可以看到。
---

## Skill-first 架構：Codex 與 toolchain 分開放

```text
~\.codex\skills\webwright\              ← Codex 讀的 skill (SKILL.md + reference/)
Documents\Codex\
├─ tools\Webwright\                     ← Python package (pip install -e .)
└─ toolchains\
   ├─ codex-skills-py312\.venv\         ← 所有 Codex skill 共用 venv
   └─ playwright-browsers\              ← Firefox / Chromium 離線快取
```

**設計重點**

因為不想污染Global 環境，所以和Codex討論安裝方式時變成下列方式：

- **不裝 global Python** — 避免污染主機環境
- **Shared venv** — 所有 repo / 所有 skill 共用，不重複裝
- Codex 只認 skill 目錄，Python / Playwright / browser **全部集中**在 `Documents\Codex\toolchains\`
- 跟既有 Node.js Playwright 環境隔離，**不共用 browser cache**（會互相清掉）

---

## 從 zip → skill：安裝步驟 + 驗證

<div class="twocol">
<div>

因為公司內網受限，Cocex無法從GitHub下載套件，採用離線安裝步驟。

**步驟**

1. 用 `Webwright-main.zip` 離線安裝
2. 抽出 `Webwright-main/skills/webwright`
3. 放進 `~\.codex\skills\webwright`
4. 修 `SKILL.md` frontmatter：`run_<id>` → `run_id`
5. 把本機 toolchain 路徑寫進 skill
6. 重啟 Codex

**範例觸發**

```text
Use webwright to open a site
and take a screenshot.
```

</div>
<div>

**驗證結果**

```text
Skill validation: Skill is valid!

Python:      3.12
Webwright:   0.1.0
Playwright:  1.60.0

Firefox:     ✅ 啟動 + 截圖
Chromium:    ✅ 啟動 + 截圖
```

</div>
</div>

> 不只確認檔案存在 — 實際用 Playwright 啟動兩個 browser，完成頁面載入 + screenshot

---

## 內網痛點 → 解法

| 痛點 | 解法 |
|---|---|
| GitHub / Playwright CDN 被公司網路擋 | 用 local zip 安裝 Webwright + browser zip 離線下載 |
| Playwright browser revision 跟版本綁定 | 把 browser zip 放進 `playwright-browsers/` |
| Python / Node Playwright 共用 cache 會互相清掉 | `PLAYWRIGHT_BROWSERS_PATH` + `PLAYWRIGHT_SKIP_BROWSER_GC=1` |
| PowerShell ⇄ Git Bash 環境變數不共用 | 兩個 shell 各自 wrapper，**指向同一個 venv** (Plugin沒有試成功) |
| 某些 Codex 版本沒有 `/plugins` | 手動寫 `~/.codex/config.toml`： |

```toml
[plugins."webwright@webwright"]
enabled = true
```

> Plugin 設定 **沒有移除** — 主用 skill，plugin 作備援。等 `/plugins` 穩定再回頭測

---

<!-- _class: lead invert -->

# 環境裝好了，拿來做什麼？

## 實戰：Office 365 Backlog 自動化 CLI

---

## 任務背景與目標

**問題**：Product Backlog 放在 Office 365 Excel Online，如何自動取得表格資料？

**目標**：可重跑的 Webwright CLI，自動抓最新 backlog → Markdown，可供後續自動化使用

**為什麼使用 Webwright**

- 資料在瀏覽器 — 如果不申請 Microsoft Entra ID， 無法透過 API 拿到資料
- 適合「登入 + 頁面操作 + 擷取結果 + 留存證據」這類流程
- 把一次性人工操作**整理成可重跑腳本** — 對 recurring job 友善

**產出形式**：`product_log.md` · `product_log.tsv` · 截圖 · 狀態 JSON · log

---

## CLI 設計：全參數化 + 兩種認證模式

<div class="twocol">
<div>

**主要參數**

- `--workbook-url`
- `--worksheet-name`（如 `Product Backlog`）
- `--auth-mode`（`interactive` / `profile`）
- `--profile-dir`
- `--keep-profile`
- `--headless`

</div>
<div>

**兩種認證模式**

- **`interactive`** — 第一次登入或 MFA，配 `--keep-profile` 保存登入狀態
- **`profile`** — 後續排程重用已登入 profile，免人工

> profile 失效時 **不強行互動登入**，回明確狀態給上游

</div>
</div>

每次執行自動建新的 `run_<id>/`，方便追溯與比對

---

## 一次執行：步驟 + 產出物

<div class="twocol">
<div>

**執行步驟**

1. 解析參數
2. 啟動 Firefox（帶 profile）
3. 開啟 workbook URL
4. 確認可存取 + 等 Excel Online 穩定
5. 複製 worksheet → Markdown + TSV

</div>
<div>

**每個 `run_<id>` 產出**

- `product_log.md` — 同事閱讀、貼 PR
- `product_log.tsv` — 後續資料處理 / 比對
- `final_script_log.txt` — 每一步動作
- `status.txt` / JSON — 給上游判斷成敗
- `screenshots/` — 「真的看到頁面」的證據

</div>
</div>

---

## 狀態碼設計 + 驗證涵蓋

<div class="twocol">
<div>

**狀態碼讓上游能分流處理**

| 碼 | 意思 |
|---|---|
| `ok` | 成功 |
| `auth_required` | profile 失效、需重登 |
| `auth_timeout` | 互動登入逾時 |
| `copy_failed` | 複製失敗 |

> 上游排程不用猜錯誤原因

</div>
<div>

**驗證涵蓋 4 種路徑**

- ✅ 未登入 profile → `auth_required`
- ✅ Interactive login + keep profile → 成功
- ✅ 後續 profile reuse → 免重登
- ✅ 最新案例 **`run_7`**：`status = ok`，共抽出 **19 列**含表頭

</div>
</div>

---

## 限制 + 價值 + 後續延伸

**踩到的限制 ⚠️**：Excel Online 複製依賴瀏覽器 + 桌面剪貼簿互動 → **Headless 模式會 `copy_failed`** → 這類擷取**不適合完全 headless**

**這套做法的價值**

- 人操作 → **可重跑流程**
- 每次都有輸出 / 證據 / 狀態碼
- 適合接排程、每日快照、週報整理、AI 摘要前置

**後續可延伸**：本週 vs 上週 backlog diff · Teams / Email / Notion 通知 · 多 worksheet / workbook 擴充

**Demo**：`python final_script.py --auth-mode profile --keep-profile` → `final_runs/run_7/product_log.md`

---

## Codex 路徑的收穫 / 限制

<div class="twocol">
<div>

### 收穫 ✅

- **Skill 比 plugin 更輕量、可移植** — 不依賴 marketplace、不靠 `/plugins` surface
- 同一套 **plan + run + verify** 契約在內網原樣可用
- Shared venv + 離線 browser cache 的模式可被其他 Codex skill 沿用
- 開發人員直接用，非開發人員可包成**一鍵安裝 script**

</div>
<div>

### 限制 ⚠️

- `/plugins` surface 不穩 → 目前只能 skill 為主、plugin 備援
- PowerShell + Git Bash 兩個 shell 環境要各自處理 wrapper
- 離線資源（Webwright zip + browser zip）需要**定期同步**
- **正式 E2E gate 還是要進專案測試框架** — Webwright 適合探索 + 生 script，不是 production gate

</div>
</div>

---

<!-- _class: lead invert -->

# 三條路徑，三種收穫

---

## 三方對照表

| 面向 | NotebookLM | Claude Code Plugin | 內網 Codex |
|---|---|---|---|
| **動機** | 快速取得技術內容 | 自己驗證 + 產可用工具 | 內網落地 + 探索 / smoke test |
| **紀律** | NotebookLM 自帶結構 | skill 強制 plan + 證據 | 同 skill 契約（plan + run + verify） |
| **可重現** | PDF 可重看，再生不一定一致 | `run_<N>` 完整記錄、可重跑 | 同樣可重跑，shared venv 統一環境 |
| **可審計** | source 引用、不完整 | screenshot + log 完整 | 同 skill，需處理離線資源 |
| **上手成本** | 最低（無需 setup） | 中（venv + plugin + Firefox） | 高（離線 zip + 兩個 shell wrapper） |
| **適合場景** | 入門掃地圖 / 教材 | 主力研究 / 產 CLI | 內網日常 / 探索性 smoke test |

---

## 推薦的研究組合

1. **NotebookLM 起手** — 幾分鐘建一張地圖，知道工具長什麼樣、哪些 claim 要驗
2. **Plugin 主力** — 親手跑、產可重用工具、留完整證據，這是「真的學會」的階段
3. **Codex 補位** — 在受限環境用相似流程驗證可遷移性，把方法論帶進公司日常

<br>

> 不是三選一，是三個階段疊著用。每一條路徑都有它**不可被其他兩條取代**的收穫。

---

## 參考檔案 / 後續

**這份分享背後的 workspace**：`/Users/peicheng/webright-test/`

- `note.md` — 完整測試筆記（六章）
- `outputs/sea_jfk_flights/` — Run 模式範例（plan.md + run_1 完整證據）
- `outputs/google_flights_cli/` — Craft 模式範例（含 # Parameters 表）

**Skill 本身的契約 / reference**：

- `~/.claude/plugins/cache/webwright/webwright/0.1.0/skills/webwright/`
  - `SKILL.md`（操作契約）/ `reference/workflow.md` / `reference/playwright_patterns.md` / `reference/cli_tool_mode.md`

**Act 1 的 NotebookLM 產出**：`slides/Webwright_Terminal_Native_AI_Agent.pdf`（14 頁，會場另開）

---

<!-- _class: lead invert -->

# Q&A
