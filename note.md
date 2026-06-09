# Webwright 測試筆記

寫於 2026-06-09，跑完 SEA→JFK（`/webwright:run`）與 LAX→SFO（`/webwright:craft`）兩個範例後的整理。

---

## 1. 環境需求

Webwright Claude Code plugin 跑起來需要的東西：

### Python 套件

`requirements.txt`：

```
playwright==1.60.0
httpx==0.28.1
pydantic==2.13.4
```

只有 `playwright` 是 `final_script.py` 真的 import 的，`httpx` / `pydantic` 是 skill 本身假設「已經裝好」的依賴（探索階段可能會用到），裝起來保險。

### 瀏覽器

```bash
.venv/bin/playwright install firefox
```

**為什麼是 Firefox 不是 Chromium？** Skill 的 `reference/playwright_patterns.md` 講得很清楚：有些網站（cars.com 之類受 Akamai 保護的）會用 TLS/HTTP2 指紋擋 Playwright Chromium，回 `ERR_HTTP2_PROTOCOL_ERROR`，但 Firefox 可以正常進。所以 skill 統一用 Firefox。

### Plugin 安裝（Claude Code 端）

```text
/plugin marketplace add microsoft/Webwright
/plugin install webwright@webwright
/reload-plugins
```

跑完會有 3 個 skill：`webwright:webwright`、`webwright:run`、`webwright:craft`。

### API key？

**不需要。** Skill 把 Webwright 原本要呼叫 OpenAI 的兩個工具（`image_qa`、`self_reflection`）換成 Claude 自己用 `Read` 看 PNG + 對照 `plan.md` 驗證——所以完全不用 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`。

（如果你要跑的是 upstream Python CLI `python -m webwright.run.cli ...`，那個還是要 API key。但那條路目前這個資料夾沒裝。）

### 一句話總結

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install firefox
# 完成。剩下在 Claude Code 裡用 /webwright:run 或 /webwright:craft
```

---

## 2. 單次跑 vs 可重複使用

Skill 有兩種模式，差別在產出的 `final_script.py` 長怎樣。

### 比較表

| 項目 | `/webwright:run` (one-shot) | `/webwright:craft` (CLI tool) |
|---|---|---|
| 觸發詞 | 「幫我查…」、「現在搜尋…」 | 「做成可重複用」、「parameterize」、「turn into CLI」 |
| 產出腳本 | 值寫死在原始碼裡 | `argparse` 包成 CLI，預設值＝這次的值 |
| 重跑同樣查詢 | ✅ `python final_script.py` | ✅ `python final_script.py`（用預設值） |
| 換不同參數 | ❌ 要改原始碼四個地方 | ✅ `python final_script.py --origin SFO ...` |
| 適合場景 | 一次性查詢、立刻要答案 | 之後會用不同參數反覆查 |
| 額外工 | 較少 | Skill 要多花時間把硬編碼處抽出來、處理日期星期動態計算等 |

### 以實際兩次跑的對照為例

**Run 模式 — `outputs/sea_jfk_flights/final_runs/run_1/final_script.py`** 把值寫死：

```python
# 1) 日期＋星期都綁定 — 換日期就抓不到按鈕
DEPARTURE_RE = re.compile(r"^Saturday, August 15, 2026")
RETURN_RE    = re.compile(r"^Thursday, August 20, 2026")

# 2) 機場全名字串 — 換航線要改
await origin_dialog.get_by_role(
    "option", name="Seattle-Tacoma International Airport (SEA)"
).click()
await dest_dialog.get_by_role(
    "option", name="John F. Kennedy International Airport (JFK)"
).click()
```

→ 重跑只能再查一次同樣的 SEA→JFK + 同樣日期（票價會變）。要查 LAX→ORD 就要改原始碼。

**Craft 模式 — `outputs/google_flights_cli/final_runs/run_1/final_script.py`** 把上面四個地方都抽出來：

```python
# 動態算 regex（從 ISO 日期反推星期/月份字串）
def _date_button_regex(iso: str) -> "re.Pattern[str]":
    d = date.fromisoformat(iso)
    return re.compile(rf"^{d:%A}, {d:%B} {d.day}, {d.year}")

# 機場代碼從參數帶入，配對「結尾是 (CODE)」的選項
origin_option_re = re.compile(rf"\({re.escape(origin_iata)}\)\s*$")
await origin_dialog.get_by_role("option", name=origin_option_re).first.click()
```

實際呼叫方式：

```bash
.venv/bin/python outputs/google_flights_cli/final_runs/run_1/final_script.py \
    --origin SEA --destination JFK \
    --depart 2026-08-15 --return 2026-08-20
```

不帶參數時用預設值（LAX→SFO，next-occurrence June 7→14，因為今年 6/7 已過 + Google Flights 只能訂 ~11 個月內，最後 cap 到 `2027-04-18 / 2027-04-25`）。

### 契約層級的差異（更深一層）

不只是「值寫死 vs argparse」這麼簡單。`/webwright:craft` 在 skill 的 `reference/cli_tool_mode.md` 裡有一份更嚴格的契約：

| 面向 | run（one-shot） | craft（CLI tool） |
|---|---|---|
| 函式包裝 | 直接 `async def main()` | 命名函式 `search_<domain>(arg_a, arg_b, …)` |
| Docstring | 不要求 | **必要**：Google-style，含 `Args:` 每個參數的型別/格式/單位/default 與 `Returns:` |
| 進入點 | 模組頂層直接 `asyncio.run(main())` | 只有 `if __name__ == "__main__":` 才碰 argparse / 啟動 browser |
| Import-safety | 不要求 | **必要**：另一個 process `importlib` 載入時不能啟瀏覽器、不能寫檔、不能上網 |
| 日誌起始行 | `step 1 action: …` | **必要**：`step 0 action: params: <name>=<value> …` 把解析後的參數記下來 |
| `plan.md` | 只要 `# Critical Points` | 還要 `# Parameters` 表（name / type / source phrase / default / 允許格式） |
| `--help` | 不要求 | 完成前必須印給使用者看 |
| 驗證 | 跑一次、CP 全勾 | 上述全部 + 不帶參數可重現 + import-safe smoke test |

換句話說 craft 不只是「外面多包個 argparse」——是把整個檔案改造成可被另一個 Python 程式 import 來用、又可獨立執行的雙模組件。

### 怎麼選

- **「我就是想知道現在這趟多少錢」** → `/webwright:run`，快。
- **「以後我會常常查不同航線」** → `/webwright:craft`，多花一次設定，之後直接 `--origin XXX --depart YYY` 就能跑。
- **先 run、後悔了想 craft** → 不用從頭做，把現有 `plan.md` 跟 `final_script.py` 當基礎，叫 skill 重構成 CLI 版即可。

### Craft 模式遇到的實戰陷阱（LAX→SFO 那次）

把 one-shot 改成 CLI 後，原本對「單一固定值」可以正常 work 的選擇器，遇到 **參數的極端值**就會炸。我們踩到兩個：

1. **日期超出可訂範圍**：natural「next June 7」算出 2027-06-07，但 Google Flights 行事曆只到 ~May 2027。one-shot 不會遇到這個（日期是寫死的、人挑過的），CLI 遇到「動態算出來的 default」就會 timeout。
   - 修法：default 算式加 `today + 320 days` 的 cap，超過就把窗口往左滑。
2. **日期不在當前可見的月份**：one-shot 兩個月後的日期，行事曆預設就看得到。CLI 跑 10 個月後，行事曆要捲下去才會 lazy render 出來。
   - 修法：寫 `_click_calendar_date()` helper，找不到就 `grid.scrollBy(0, 800)` 一格一格捲，找到再點。

這些修法都加在 craft 的 `final_script.py` 裡（`_next_trip_window` 跟 `_click_calendar_date`）。run 版本沒有這兩段——因為對寫死的值不需要。

---

## 3. 套件相依（兩種模式用同一套）

跟「換不同任務」、「切換 run/craft」**完全無關**——14 個套件是 day 0 一次 `pip install playwright httpx pydantic` 就裝完的。從那之後我沒再跑過任何 `pip install`。

### `pip freeze` 拆解

```
playwright==1.60.0       ← 直接 import（final_script.py 用 .async_api）
httpx==0.28.1            ← skill 假設要在，實際沒用到
pydantic==2.13.4         ← skill 假設要在，實際沒用到
---- 以下是上述三個的傳遞依賴，pip 自動裝 ----
annotated-types==0.7.0   ← pydantic
anyio==4.13.0            ← httpx
certifi==2026.5.20       ← httpx
greenlet==3.5.1          ← playwright
h11==0.16.0              ← httpx
httpcore==1.0.9          ← httpx
idna==3.18               ← httpx
pydantic_core==2.46.4    ← pydantic 主體
pyee==13.0.1             ← playwright
typing-inspection==0.4.2 ← pydantic
typing_extensions==4.15.0← pydantic
```

`requirements.txt` 只鎖最上面三個 top-level，其他 11 個 pip 會自動補。

### 兩支 `final_script.py` 實際 import 的東西

| | SEA→JFK（run） | LAX→SFO（craft） |
|---|---|---|
| stdlib | `asyncio`, `re`, `pathlib` | `asyncio`, `re`, `pathlib`, **`datetime`**, **`argparse`** |
| 第三方 | `playwright.async_api` | `playwright.async_api` |

Craft 多 import 的 `datetime`（算動態日期 default）和 `argparse`（CLI flag）**都是 Python 標準函式庫**，不會出現在 `pip freeze`、不算第三方套件。

### 結論

- **新增任務不會帶來新套件**：兩個 task 用一樣的環境。
- **run 換 craft 不會帶來新套件**：craft 多的需求（日期計算、CLI parser）都靠 stdlib 解決。
- **`httpx` / `pydantic` 至今沒被任何腳本碰過**：留著是為了對 skill 環境契約禮貌。如果要極簡，`requirements.txt` 可以縮成只有 `playwright==1.60.0`，但這樣就跟 skill 的 `SKILL.md` 對不上。
- **新套件什麼時候才會需要加？** 當 skill 探索階段或 final_script 要做的事超出「Playwright + stdlib」範圍時，例如：呼叫額外 API 解析資料（要加 `requests` / `httpx`，雖然後者已經在了）、要操作 PDF / Excel、要做圖像辨識等。一般的 web scraping / form filling 都不需要。

---

## 4. Skill 寫死的硬性規矩（不能改）

不論哪種模式都要遵守，否則 self-verify 會被擋下來：

- Playwright Firefox + headless + viewport **1280×1800**。
- **不准** `page.screenshot(full_page=True)`（探索、debug、final 都不行）。
- 用站內的篩選/排序控制元件，搜尋框 query 不算「篩選」。
- 數字、日期、單位 constraint **要精確**，不可以放寬到 bucket。
- 篩選器選了之後若被收起來看不到，要重新打開或截到 chip / summary 才算數。
- 跑完要逐項對 `plan.md` 的 CP 用 `Read` 看 PNG 驗證。

---

## 5. 產物目錄結構備忘

```
outputs/<task_id>/
├─ plan.md                                     # 關鍵點清單（CP1..CPn）
├─ screenshots/                                # 探索階段的草稿截圖
└─ final_runs/
   ├─ run_1/
   │  ├─ final_script.py
   │  ├─ final_script_log.txt                  # 每步一行 + FINAL_RESPONSE
   │  └─ screenshots/final_execution_*.png     # 每個 CP 對應一張
   └─ run_2/                                   # 若 run_1 有 CP 沒過，修完重跑放這
      └─ ...
```

驗證未通過時不是改 `run_1`、是開新的 `run_<N+1>`。`run_<N>` 永遠是一次乾淨的執行紀錄。

---

## 6. 純 prompt 寫 Playwright vs 用 Webwright skill

最後一個容易混淆的問題：「我直接叫 Claude 用 Playwright 寫程式不就好了？跟用 skill 差在哪？」

### 一句話對照

> **沒有 skill**：你叫 Claude 解任務，他用 Playwright 寫程式給你。
> **有 skill**：你叫 Claude 解任務，他用 Playwright 寫程式給你，**但要遵守一份固定的工作流契約**。

**技術棧零差別**——同一支 Claude、同一個 Playwright。差別在流程、產物、紀律。

### 八個面向

| 面向 | 純 prompt | 用 Webwright skill |
|---|---|---|
| **規劃** | 通常直接寫 code，邊跑邊改 | 強制先寫 `plan.md`，把任務拆成「可獨立驗證的 Critical Points」 |
| **驗證標準** | 「script 沒崩 → 應該成功了」 | 每個 CP 要對應一張 PNG 或一行 log，逐張 `Read` 確認看得到證據 |
| **失敗處理** | 在原檔上 patch 到能跑為止 | 每次乾淨執行放 `run_<N>/`，失敗就開 `run_<N+1>`，保留所有嘗試紀錄 |
| **瀏覽器/截圖預設** | Playwright default (Chromium)、viewport 隨意 | Firefox（避 TLS 指紋擋）、viewport 1280×1800、禁 `full_page` |
| **常見錯誤防呆** | 「我搜尋 cheapest 然後看排序最上面那筆」可能會過 | 硬規矩：ranking 語意必須用站內 sort/filter 控制，搜尋框打字不算「篩選」 |
| **可重用契約** | 你說「做成 CLI」他就包個 argparse；細節各次不同 | `/webwright:craft` 有明確契約（見 §2） |
| **產物** | 一份 .py，可能沒 log 沒截圖 | `plan.md` + `final_runs/run_<N>/{final_script.py, log, screenshots/}` 完整 audit trail |
| **跨 session 一致性** | 兩個 session 解同類型任務組織方式可能天差地遠 | 結構固定，第二週回來看第一週的 task 仍然認得出來 |

### 拿這次 SEA→JFK 做對照

**純 prompt 路徑** — Claude 可能會：
1. 直接寫一份 `flight_search.py`
2. 跑完印出 `top result: Alaska $501`
3. 你問「真的有套對日期嗎？」→ 「應該有，URL 裡看到 2026-08-15」
4. 沒有截圖、沒有 plan、沒有可被後人翻閱的證據

**Skill 路徑** — 也就是我們實際跑的：
1. 寫 `plan.md`：7 個 CP，每個都標明用哪張截圖或哪行 log 驗證
2. 探索階段先用 scratch script 摸清楚 selector
3. 寫 `final_runs/run_1/final_script.py` 並執行
4. 對著 `plan.md` 一個個 CP 把對應的 PNG `Read` 出來看：
   - CP4「Departure 是 2026-08-15」→ 看到截圖裡 "August 2026" 月份欄、第 15 天圈藍 → 打勾
   - CP6「結果頁載入了正確路線」→ URL 裡 `SEA + JFK + 2026-08-15 + 2026-08-20` + body 標題 "Seattle SEA → New York JFK" → 打勾
5. 全部勾完才回報「完成」並給最終資料

兩條路最後都得到 Alaska $501，但**第二條留下證據可以被審計**。

### 什麼時候用 skill 過頭、什麼時候划算

**Skill 是 overkill：**
- 「打開這個 URL 截個圖給我看」← 一行 heredoc 就好
- 「重現我這個 bug」← 一次性、流程短、不需要稽核
- 已經有 working script、只想小改 selector

**Skill 真的賺到：**
- 任務有多重 constraint，容易「漏勾一項但聲稱成功」（例：「過濾 BMW、4 門、紅色、10 萬以下」這種四個獨立條件）
- 你之後會回來看「當初到底有沒有真的做到 X」
- 你想把這個任務變成可重複用的工具（→ craft）
- 你不想每次都自己決定「截圖放哪、瀏覽器用哪個、viewport 多大、要不要 full_page」

### 隱藏好處：兩份 reference 手冊

`~/.claude/plugins/cache/webwright/webwright/0.1.0/skills/webwright/reference/` 下面：
- `playwright_patterns.md` — ARIA snapshot 套路、scroll 出未渲染月份的 recipe、「優先用 interactive form filling 而不是 deep-link URL」這條準則
- `workflow.md` — plan → explore → final → verify 的細節流程

純 prompt 路徑沒這些——Claude 會憑直覺寫，每次發現一樣的坑（Akamai 擋 Chromium、行事曆 lazy render…）都要重新踩一次。我們這次 craft LAX→SFO 踩到的「行事曆只到 ~11 月」如果沒寫進 `plan.md` / note，下次也會再踩。

### 結論

Skill **不是讓 Claude 變聰明**——他用的還是同一個腦袋、同一個 Playwright。Skill 是**讓 Claude 變有紀律**：強迫事先寫計畫、事後拿證據驗證、檔案放固定位置、踩過的坑寫進 reference 給下次用。

用法分水嶺：

- **偶爾叫 Claude 跑個 web 任務、結果對就好** → 純 prompt 路徑夠用
- **要把這當例行工具（會回來、會審計、會做成 CLI 給別人用）** → skill 的契約成本就回本了
