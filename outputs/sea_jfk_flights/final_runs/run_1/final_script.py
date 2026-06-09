"""Round-trip SEA -> JFK on 2026-08-15 / 2026-08-20 via Google Flights."""

import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright

RUN_DIR = Path(__file__).parent
SCREENSHOTS = RUN_DIR / "screenshots"
SCREENSHOTS.mkdir(parents=True, exist_ok=True)
LOG = RUN_DIR / "final_script_log.txt"
LOG.write_text("")

START_URL = "https://www.google.com/travel/flights?hl=en&curr=USD"
DEPARTURE_RE = re.compile(r"^Saturday, August 15, 2026")
RETURN_RE = re.compile(r"^Thursday, August 20, 2026")


def log(step: int, msg: str) -> None:
    line = f"step {step} action: {msg}\n"
    with LOG.open("a") as f:
        f.write(line)
    print(line, end="")


def shot(step: int, action: str):
    return str(SCREENSHOTS / f"final_execution_{step}_{action}.png")


async def main():
    async with async_playwright() as pw:
        browser = await pw.firefox.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 1800}, locale="en-US"
        )
        page = await ctx.new_page()

        await page.goto(START_URL, wait_until="domcontentloaded")
        await page.wait_for_timeout(2500)
        await page.screenshot(path=shot(1, "open_google_flights"))
        log(1, "opened Google Flights landing page")

        # CP1: confirm Round trip is the active ticket type. The accessible
        # name encodes the current state, e.g. "Change ticket type. Round trip".
        trip_combo = page.get_by_role("combobox", name="Change ticket type. Round trip")
        trip_count = await trip_combo.count()
        log(2, f"round-trip combobox match count = {trip_count}")
        await page.screenshot(path=shot(2, "trip_type_round_trip"))
        assert trip_count > 0, "Round trip combobox not found — default may have changed"

        # CP2: origin SEA - Seattle-Tacoma Intl
        await page.get_by_role("combobox", name="Where from?").click()
        await page.wait_for_timeout(700)
        origin_dialog = page.get_by_role("dialog", name="Enter your origin")
        await origin_dialog.get_by_role("combobox", name="Where else?").fill("SEA")
        await page.wait_for_timeout(1500)
        await page.screenshot(path=shot(3, "origin_typed_SEA"))
        await origin_dialog.get_by_role(
            "option", name="Seattle-Tacoma International Airport (SEA)"
        ).click()
        await page.wait_for_timeout(900)
        log(3, "selected origin Seattle-Tacoma International Airport (SEA)")
        origin_value = await page.get_by_role(
            "combobox", name="Where from?"
        ).get_attribute("aria-label")
        # The visible text content of the combobox is the chosen value
        origin_text = await page.get_by_role(
            "combobox", name="Where from?"
        ).inner_text()
        log(4, f"origin combobox text = {origin_text!r}")
        await page.screenshot(path=shot(4, "origin_SEA_set"))

        # CP3: destination JFK
        await page.get_by_role("combobox", name="Where to?").click()
        await page.wait_for_timeout(700)
        dest_dialog = page.get_by_role("dialog", name="Enter your destination")
        await dest_dialog.get_by_role("combobox", name="Where to?").fill("JFK")
        await page.wait_for_timeout(1500)
        await page.screenshot(path=shot(5, "dest_typed_JFK"))
        await dest_dialog.get_by_role(
            "option", name="John F. Kennedy International Airport (JFK)"
        ).click()
        await page.wait_for_timeout(900)
        log(5, "selected destination John F. Kennedy International Airport (JFK)")
        dest_text = await page.get_by_role(
            "combobox", name="Where to?"
        ).inner_text()
        log(6, f"destination combobox text = {dest_text!r}")
        await page.screenshot(path=shot(6, "dest_JFK_set"))

        # CP4 + CP5: pick dates 2026-08-15 (Sat) and 2026-08-20 (Thu)
        await page.get_by_role("textbox", name="Departure").click()
        await page.wait_for_timeout(1500)
        await page.screenshot(path=shot(7, "calendar_open"))

        # Departure: 2026-08-15
        dep_btn = page.get_by_role("button", name=DEPARTURE_RE).first
        await dep_btn.scroll_into_view_if_needed()
        await page.wait_for_timeout(500)
        await dep_btn.click()
        await page.wait_for_timeout(700)
        log(7, "clicked Departure date Saturday August 15 2026")
        await page.screenshot(path=shot(8, "departure_2026_08_15_picked"))

        # Return: 2026-08-20
        ret_btn = page.get_by_role("button", name=RETURN_RE).first
        await ret_btn.scroll_into_view_if_needed()
        await page.wait_for_timeout(500)
        await ret_btn.click()
        await page.wait_for_timeout(700)
        log(8, "clicked Return date Thursday August 20 2026")
        await page.screenshot(path=shot(9, "return_2026_08_20_picked"))

        # Click Done to commit the date range (button inside the calendar dialog)
        try:
            done_btn = page.get_by_role("button", name=re.compile(r"^Done"))
            await done_btn.first.click()
            log(9, "clicked Done on date picker")
        except Exception as e:
            log(9, f"no Done button found: {e!r}")
        await page.wait_for_timeout(900)
        await page.screenshot(path=shot(10, "dates_committed"))

        # Read back the textbox values to confirm
        dep_val = await page.get_by_role("textbox", name="Departure").input_value()
        ret_val = await page.get_by_role("textbox", name="Return").input_value()
        log(10, f"Departure textbox value = {dep_val!r}, Return textbox value = {ret_val!r}")

        # CP6: submit search
        # After both ends are filled the button typically reads "Search"
        search_btn = None
        for label in ["Search", "Explore"]:
            cand = page.get_by_role("button", name=label)
            if await cand.count() > 0:
                search_btn = cand.first
                log(11, f"using submit button labelled {label!r}")
                break
        assert search_btn is not None, "no Search/Explore button found"
        await search_btn.click()

        # Wait for the results page (URL changes to /flights/search...)
        try:
            await page.wait_for_url(re.compile(r"/travel/flights/search"), timeout=20000)
        except Exception:
            pass
        await page.wait_for_timeout(3500)
        await page.screenshot(path=shot(11, "results_page"))
        log(12, f"results URL = {page.url}")

        # Read the page heading/text to confirm the route
        heading_blob = await page.locator("body").inner_text()
        snippet = heading_blob[:1200].replace("\n", " | ")
        log(13, f"results body head = {snippet}")

        # CP7: capture the top "Best" flight result
        # The first result is the "Best departing flights" list, first item
        try:
            best_section = page.get_by_role("tabpanel").first
            # Or list region "Best departing flights"
            top_item = page.get_by_role("listitem").first
            top_text = (await top_item.inner_text()).strip()
        except Exception as e:
            top_text = f"<top item read failed: {e}>"
        top_text_short = top_text.replace("\n", " | ")[:600]
        log(14, f"top result snippet = {top_text_short}")
        await page.screenshot(path=shot(12, "best_top_result"))

        # Try to extract a price like $###
        price_match = re.search(r"\$[\d,]{2,6}", top_text)
        final_price = price_match.group(0) if price_match else "<no price parsed>"

        with LOG.open("a") as f:
            f.write(f"\nFINAL_RESPONSE: top Best result = {top_text_short!r}; parsed price = {final_price}\n")

        await browser.close()


asyncio.run(main())
