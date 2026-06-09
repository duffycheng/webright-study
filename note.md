# Webwright 測試筆記

寫於 2026-06-09，跑完 SEA→JFK 範例後的整理。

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

### 以這次的 SEA→JFK 為例

我們跑的是 `/webwright:run`，所以 `outputs/sea_jfk_flights/final_runs/run_1/final_script.py` 寫死了：

```python
# 1) 日期＋星期都綁定 — 換日期就抓不到按鈕
DEPARTURE_RE = re.compile(r"^Saturday, August 15, 2026")
RETURN_RE   = re.compile(r"^Thursday, August 20, 2026")

# 2) 機場名稱字串 — 換航線要改
await origin_dialog.get_by_role(
    "option", name="Seattle-Tacoma International Airport (SEA)"
).click()
await dest_dialog.get_by_role(
    "option", name="John F. Kennedy International Airport (JFK)"
).click()
```

→ 重跑這個腳本只能再查一次 SEA→JFK 同樣日期（票價可能變動）。要查 LAX→ORD 就要改原始碼。

如果當初用的是 `/webwright:craft`，產出會長這樣：

```bash
python search_flights.py \
    --origin SEA --destination JFK \
    --depart 2026-08-15 --return 2026-08-20 \
    [--passengers 1] [--class economy]
```

腳本內部會：
- 用 `datetime` 從 `--depart` 算出星期幾，動態組 `f"{weekday}, {month} {day}, {year}"` 給 regex
- 機場代碼從 `--origin` / `--destination` 帶進去搜尋
- 預設值就是 `SEA / JFK / 2026-08-15 / 2026-08-20`，所以不帶任何參數跑就等同 one-shot 版

### 怎麼選

- **「我就是想知道現在這趟多少錢」** → `/webwright:run`，快。
- **「以後我會常常查不同航線」** → `/webwright:craft`，多花一次設定，之後直接 `--origin XXX --depart YYY` 就能跑。
- **先 run、後悔了想 craft** → 不用從頭做，把現有 `plan.md` 跟 `final_script.py` 當基礎，叫 skill 重構成 CLI 版即可。

---

## 3. Skill 寫死的硬性規矩（不能改）

不論哪種模式都要遵守，否則 self-verify 會被擋下來：

- Playwright Firefox + headless + viewport **1280×1800**。
- **不准** `page.screenshot(full_page=True)`（探索、debug、final 都不行）。
- 用站內的篩選/排序控制元件，搜尋框 query 不算「篩選」。
- 數字、日期、單位 constraint **要精確**，不可以放寬到 bucket。
- 篩選器選了之後若被收起來看不到，要重新打開或截到 chip / summary 才算數。
- 跑完要逐項對 `plan.md` 的 CP 用 `Read` 看 PNG 驗證。

---

## 4. 產物目錄結構備忘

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
