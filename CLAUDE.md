# CLAUDE.md

## Purpose of this folder

Scratch workspace for testing [microsoft/webwright](https://github.com/microsoft/webwright) — Microsoft's open-source browser-agent framework — specifically via the **Webwright Claude Code plugin** (the skill-based adaptation that replaces Webwright's own LLM loop with Claude Code as the driver).

The upstream Python package (`python -m webwright.run.cli ...`) is **not** installed here. If you want to test that path instead, clone the repo separately.

## What Webwright is

A framework where an LLM writes and executes **Playwright scripts** to drive a browser, rather than predicting one DOM action at a time. In the Claude Code adaptation, Claude itself plays the role of the agent loop and uses the `Bash` / `Read` tools directly — no `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` is required for the skill to function.

## Setup

A local virtualenv at `.venv/` holds Playwright + supporting deps; Firefox is downloaded via `playwright install`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install firefox
```

The plugin itself was installed via Claude Code's plugin manager:

```text
/plugin marketplace add microsoft/Webwright
/plugin install webwright@webwright
/reload-plugins
```

This exposes three skills (`webwright:webwright`, `webwright:run`, `webwright:craft`) and the matching slash commands.

## Running a task

Inside Claude Code, invoke one of:

| Command | Mode | Output `final_script.py` |
|---|---|---|
| `/webwright:run <task>` | One-shot — values baked in | Hard-coded to the literal inputs |
| `/webwright:craft <task>` | Parameterized CLI tool | `argparse` wrapper, defaults = this task |

The skill writes everything under `outputs/<task_id>/`:

```
outputs/<task_id>/
  plan.md                              # numbered critical points (CPs)
  screenshots/                         # scratch exploration shots
  final_runs/run_<N>/
    final_script.py                    # the executable artifact
    final_script_log.txt               # one line per step + FINAL_RESPONSE
    screenshots/final_execution_*.png  # one shot per CP
```

A clean run = every CP in `plan.md` ticked off, each citing a screenshot or log line.

## Running a generated script directly

After the skill produces `final_script.py`, re-run it any time with the venv Python:

```bash
.venv/bin/python outputs/<task_id>/final_runs/run_<N>/final_script.py
```

One-shot scripts re-execute the exact same query (live prices/availability may differ). `/webwright:craft` scripts accept CLI flags for variations.

## Hard rules the skill enforces

- Playwright Firefox, headless, viewport **1280×1800**.
- **Never** `page.screenshot(full_page=True)`.
- Use site filter/sort controls — a search-box query never substitutes for a dedicated filter.
- Numeric / date / quantity constraints are exact, not "bucket close enough".
- Verify with `Read` on PNGs against `plan.md` before declaring done.

Full operating contract lives in the skill itself:
`~/.claude/plugins/cache/webwright/webwright/0.1.0/skills/webwright/SKILL.md`
(plus `reference/playwright_patterns.md` and `reference/workflow.md`).

## Worked example in this folder

`outputs/sea_jfk_flights/` — round-trip SEA → JFK on 2026-08-15 / 2026-08-20.
- `plan.md` has 7 ticked CPs with screenshot citations.
- `final_runs/run_1/` ran cleanly; final datum = Alaska, 7:00 AM – 3:29 PM, 5h 29m nonstop, **$501 round trip** (top "Best" result; cheapest fare on page from $421).

## Upstream reference (not used here)

The upstream Python CLI lives in [`src/webwright/`](https://github.com/microsoft/webwright/tree/main/src/webwright) and is invoked as `python -m webwright.run.cli -c base.yaml -c model_claude.yaml -t "..." --start-url ... --task-id ... -o outputs/default`. It needs an `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `OPENROUTER_API_KEY`. Reported benchmarks: 86.7% Online-Mind2Web, 60.1% Odysseys.
