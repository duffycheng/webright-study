"""Parameterized Google Flights round-trip search (Webwright CLI tool mode).

The reusable function ``search_google_flights`` drives a headless Firefox
through the standard Google Flights search form. Argparse defaults reproduce
the original task (LAX -> SFO, depart next-occurring 06-07, return next-
occurring 06-14) so ``python final_script.py`` with no flags re-runs it.
"""

import asyncio
import re
from datetime import date, timedelta
from pathlib import Path

from playwright.async_api import async_playwright

# --- Fixed (site-level) constants -----------------------------------------
START_URL = "https://www.google.com/travel/flights?hl=en&curr=USD"

# --- Per-run artifact paths (paths only — no I/O at import time) ----------
RUN_DIR = Path(__file__).parent
SCREENSHOTS = RUN_DIR / "screenshots"
LOG = RUN_DIR / "final_script_log.txt"


def _log(step: int, msg: str) -> None:
    line = f"step {step} action: {msg}\n"
    with LOG.open("a") as f:
        f.write(line)
    print(line, end="")


def _shot(step: int, action: str) -> str:
    return str(SCREENSHOTS / f"final_execution_{step}_{action}.png")


def _date_button_regex(iso: str) -> "re.Pattern[str]":
    """Build the regex that matches a Google Flights calendar day button.

    Accessible-name format on the day cell is
    ``<Weekday>, <Month> <day>, <year>, <price ...>``.
    """
    d = date.fromisoformat(iso)
    return re.compile(rf"^{d:%A}, {d:%B} {d.day}, {d.year}")


# Google Flights' calendar only allows ~11 months ahead. Use a conservative
# 320-day horizon so the default-args run always lands inside the bookable
# window even when the user's literal MM-DD rolls just past it.
DEFAULT_HORIZON_DAYS = 320


def _next_trip_window(
    depart_md: "tuple[int, int]",
    return_md: "tuple[int, int]",
    today: "date | None" = None,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
) -> "tuple[str, str]":
    """Pick a (depart, return) ISO pair within Google Flights' booking window.

    Step 1: take the natural next-occurrence of each MM-DD (rolls to next
    year if this-year's MM-DD has already passed; return then rolls one
    more year if it falls before depart).

    Step 2: if the natural pair would push past the calendar horizon
    (``today + horizon_days``), slide the window left so ``return`` lands
    on the horizon while preserving the original trip length.
    """
    today = today or date.today()
    dep = date(today.year, *depart_md)
    if dep < today:
        dep = date(today.year + 1, *depart_md)
    ret = date(dep.year, *return_md)
    if ret < dep:
        ret = date(dep.year + 1, *return_md)
    gap = (ret - dep).days
    horizon = today + timedelta(days=horizon_days)
    if ret > horizon:
        ret = horizon
        dep_proposed = ret - timedelta(days=gap)
        dep = dep_proposed if dep_proposed >= today else today + timedelta(days=1)
        if ret < dep:
            ret = dep + timedelta(days=gap)
    return dep.isoformat(), ret.isoformat()


async def _click_calendar_date(page, iso: str, label: str) -> None:
    """Click a Google Flights calendar cell for ``iso``, scrolling the grid
    until the cell renders. Raises ``LookupError`` if the date isn't
    reachable (typically past the ~11-month booking window).
    """
    target_re = _date_button_regex(iso)
    btn = page.get_by_role("button", name=target_re).first
    grid = page.get_by_role("grid").first
    for _ in range(25):
        if await btn.count() > 0:
            await btn.scroll_into_view_if_needed()
            await page.wait_for_timeout(250)
            await btn.click()
            return
        await grid.evaluate("el => el.scrollBy(0, 800)")
        await page.wait_for_timeout(300)
    raise LookupError(
        f"{label} {iso} not selectable in Google Flights calendar — "
        f"likely beyond the ~11-month booking horizon."
    )


async def search_google_flights(
    origin: str,
    destination: str,
    depart: str,
    return_date: str,
) -> dict:
    """Run a round-trip Google Flights search and return the top "Best" card.

    Opens https://www.google.com/travel/flights, fills the origin and
    destination typeahead with the given IATA codes, picks the departure
    and return dates from the calendar by matching cells on their
    accessible name (``"<Weekday>, <Month> <day>, <year>, ..."``), submits
    the search, and reads back the first card in the "Top departing
    flights" list under the default "Best" sort. All steps are
    instrumented: screenshots into ``screenshots/`` and one log line per
    constraint-relevant action into ``final_script_log.txt``.

    Args:
        origin: 3-letter IATA code of the origin airport (e.g. ``"LAX"``).
            Matched against options whose accessible name ends in
            ``"(<CODE>)"``. Default: ``"LAX"``.
        destination: 3-letter IATA code of the destination airport
            (e.g. ``"SFO"``). Same matching rule as ``origin``.
            Default: ``"SFO"``.
        depart: Departure date in ISO format ``YYYY-MM-DD``. Must be a
            date Google Flights currently allows (i.e. not in the past).
            Default: next occurrence of 06-07 from today.
        return_date: Return date in ISO format ``YYYY-MM-DD``; must be
            on or after ``depart``.
            Default: next occurrence of 06-14 on or after ``depart``.

    Returns:
        dict with keys:
            - ``url`` (str): the resolved results-page URL.
            - ``top_summary`` (str): up-to-600-char snippet of the top
              "Best" card (carrier, times, duration, stops, emissions,
              price).
            - ``price`` (str | None): parsed price token (e.g. ``"$129"``)
              from ``top_summary``, or ``None`` if no match.
    """
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    LOG.write_text("")
    _log(
        0,
        f"params: origin={origin} destination={destination} "
        f"depart={depart} return={return_date}",
    )

    origin_iata = origin.strip().upper()
    dest_iata = destination.strip().upper()
    origin_option_re = re.compile(rf"\({re.escape(origin_iata)}\)\s*$")
    dest_option_re = re.compile(rf"\({re.escape(dest_iata)}\)\s*$")

    async with async_playwright() as pw:
        browser = await pw.firefox.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 1800}, locale="en-US"
        )
        page = await ctx.new_page()

        await page.goto(START_URL, wait_until="domcontentloaded")
        await page.wait_for_timeout(2500)
        await page.screenshot(path=_shot(1, "open_google_flights"))
        _log(1, "opened Google Flights landing page")

        # CP1: round-trip is the default
        rt = page.get_by_role(
            "combobox", name="Change ticket type. Round trip"
        )
        rt_count = await rt.count()
        assert rt_count > 0, "Round trip combobox not found (default changed?)"
        await page.screenshot(path=_shot(2, "trip_type_round_trip"))
        _log(2, f"round-trip combobox match count = {rt_count}")

        # CP2: origin
        await page.get_by_role("combobox", name="Where from?").click()
        await page.wait_for_timeout(700)
        origin_dialog = page.get_by_role("dialog", name="Enter your origin")
        await origin_dialog.get_by_role(
            "combobox", name="Where else?"
        ).fill(origin_iata)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=_shot(3, f"origin_typed_{origin_iata}"))
        origin_option = origin_dialog.get_by_role(
            "option", name=origin_option_re
        ).first
        await origin_option.wait_for(timeout=8000)
        await origin_option.click()
        await page.wait_for_timeout(900)
        _log(3, f"selected origin airport matching (...{origin_iata})")
        await page.screenshot(path=_shot(4, f"origin_{origin_iata}_set"))

        # CP3: destination
        await page.get_by_role("combobox", name="Where to?").click()
        await page.wait_for_timeout(700)
        dest_dialog = page.get_by_role("dialog", name="Enter your destination")
        await dest_dialog.get_by_role(
            "combobox", name="Where to?"
        ).fill(dest_iata)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=_shot(5, f"dest_typed_{dest_iata}"))
        dest_option = dest_dialog.get_by_role(
            "option", name=dest_option_re
        ).first
        await dest_option.wait_for(timeout=8000)
        await dest_option.click()
        await page.wait_for_timeout(900)
        _log(4, f"selected destination airport matching (...{dest_iata})")
        await page.screenshot(path=_shot(6, f"dest_{dest_iata}_set"))

        # CP4: departure
        await page.get_by_role("textbox", name="Departure").click()
        await page.wait_for_timeout(1500)
        await page.screenshot(path=_shot(7, "calendar_open"))
        await _click_calendar_date(page, depart, label="Departure")
        await page.wait_for_timeout(700)
        _log(5, f"clicked Departure date {depart}")
        await page.screenshot(path=_shot(8, f"departure_{depart}_picked"))

        # CP5: return
        await _click_calendar_date(page, return_date, label="Return")
        await page.wait_for_timeout(700)
        _log(6, f"clicked Return date {return_date}")
        await page.screenshot(path=_shot(9, f"return_{return_date}_picked"))

        try:
            await page.get_by_role(
                "button", name=re.compile(r"^Done")
            ).first.click()
            _log(7, "clicked Done on date picker")
        except Exception as e:
            _log(7, f"no Done button found: {e!r}")
        await page.wait_for_timeout(900)
        await page.screenshot(path=_shot(10, "dates_committed"))

        dep_val = await page.get_by_role(
            "textbox", name="Departure"
        ).input_value()
        ret_val = await page.get_by_role(
            "textbox", name="Return"
        ).input_value()
        _log(
            8,
            f"Departure textbox = {dep_val!r}, Return textbox = {ret_val!r}",
        )

        # CP6: submit search
        search_btn = None
        for label in ["Search", "Explore"]:
            cand = page.get_by_role("button", name=label)
            if await cand.count() > 0:
                search_btn = cand.first
                _log(9, f"using submit button labelled {label!r}")
                break
        assert search_btn is not None, "no Search/Explore button found"
        await search_btn.click()
        try:
            await page.wait_for_url(
                re.compile(r"/travel/flights/search"), timeout=20000
            )
        except Exception:
            pass
        await page.wait_for_timeout(3500)
        await page.screenshot(path=_shot(11, "results_page"))
        _log(10, f"results URL = {page.url}")

        body = await page.locator("body").inner_text()
        body_short = body[:1500].replace("\n", " | ")
        _log(11, f"results body head = {body_short}")

        # CP7: top "Best" result
        try:
            top_text = (
                await page.get_by_role("listitem").first.inner_text()
            ).strip()
        except Exception as e:
            top_text = f"<top item read failed: {e}>"
        top_short = top_text.replace("\n", " | ")[:600]
        _log(12, f"top result snippet = {top_short}")
        await page.screenshot(path=_shot(12, "best_top_result"))

        m = re.search(r"\$[\d,]{2,6}", top_text)
        price = m.group(0) if m else None

        with LOG.open("a") as f:
            f.write(
                "\nFINAL_RESPONSE: "
                f"route={origin_iata}->{dest_iata} "
                f"depart={depart} return={return_date}; "
                f"top Best result={top_short!r}; parsed price={price}\n"
            )

        await browser.close()
        return {
            "url": page.url,
            "top_summary": top_short,
            "price": price,
        }


if __name__ == "__main__":
    import argparse

    _dep_default, _ret_default = _next_trip_window((6, 7), (6, 14))

    parser = argparse.ArgumentParser(
        description=(
            "Search Google Flights for a round-trip ticket between two "
            "airports and report the top \"Best\" result."
        ),
    )
    parser.add_argument(
        "--origin", type=str, default="LAX",
        help=(
            "3-letter IATA code of the origin airport. "
            "Matched against options whose accessible name ends in (CODE). "
            "Default: LAX."
        ),
    )
    parser.add_argument(
        "--destination", type=str, default="SFO",
        help=(
            "3-letter IATA code of the destination airport. "
            "Same matching rule as --origin. Default: SFO."
        ),
    )
    parser.add_argument(
        "--depart", type=str, default=_dep_default,
        help=(
            "Departure date in ISO format YYYY-MM-DD. Must be selectable "
            "in Google Flights' calendar (~11 months ahead max). "
            f"Default: next occurrence of 06-07, slid left to fit the "
            f"booking horizon (currently {_dep_default})."
        ),
    )
    parser.add_argument(
        "--return", dest="return_date", type=str, default=_ret_default,
        help=(
            "Return date in ISO format YYYY-MM-DD; must be on/after "
            "--depart and within the calendar's booking horizon. "
            f"Default: 7 days after --depart (currently {_ret_default})."
        ),
    )
    args = parser.parse_args()
    result = asyncio.run(search_google_flights(**vars(args)))
    print(result)
