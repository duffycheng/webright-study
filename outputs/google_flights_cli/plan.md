# Task

search a ticket on Google Flights from LAX to SFO depart June 7 return June 14

Year is unspecified. Defaults resolve to the **next-occurring** June 7 / June 14 from today, **but** Google Flights only allows booking ~11 months ahead, so the natural next-occurrence (2027-06-07 / 2027-06-14 from today 2026-06-09) lands just past the calendar horizon. To keep the no-arg run reproducible, the default window is **slid left** so `return` lands on `today + 320 days` while preserving the 7-day trip length: resolved defaults are **`depart=2027-04-18`, `return=2027-04-25`**.

Passing `--depart` / `--return` explicitly overrides this — the cap only applies to defaults.

# Parameters

| name          | type | source phrase from task        | default                           | allowed / format                                   |
|---------------|------|--------------------------------|-----------------------------------|----------------------------------------------------|
| `origin`      | str  | "from LAX"                     | `"LAX"`                           | 3-letter IATA code; must match an airport option in the origin typeahead. |
| `destination` | str  | "to SFO"                       | `"SFO"`                           | 3-letter IATA code; must match an airport option in the destination typeahead. |
| `depart`      | str  | "depart June 7"                | next-occurrence of `06-07`, slid left to fit Google Flights' ~11-month horizon → `2027-04-18` for today 2026-06-09 | ISO `YYYY-MM-DD`; must be selectable in the calendar (~11-month max). |
| `return_date` | str  | "return June 14"               | `depart + 7 days` (preserves the natural June 7 → June 14 gap) → `2027-04-25` | ISO `YYYY-MM-DD`; must be on/after `depart` and within the calendar horizon. |

Items intentionally fixed (NOT parameters):

- Start URL = `https://www.google.com/travel/flights?hl=en&curr=USD`.
- Trip type = Round trip (Google Flights default; switching it would change the workflow shape).
- Passengers = 1, cabin = Economy (Google Flights defaults; the task did not mention either).
- Selector strategy (role + accessible-name regex).

# Critical Points

- [x] CP0: `final_script_log.txt` line 1 = `step 0 action: params: origin=LAX destination=SFO depart=2027-04-18 return=2027-04-25`.
- [x] CP1: Round-trip is the active ticket type. Evidence: log step 2 (`round-trip combobox match count = 1`), screenshot `final_execution_2_trip_type_round_trip.png`.
- [x] CP2: Origin = **Los Angeles International Airport (LAX)**. Evidence: log step 3, screenshot `final_execution_4_origin_LAX_set.png` shows "Los Angeles (LAX)" in the origin field; results body header reads "Los Angeles LAX".
- [x] CP3: Destination = **San Francisco International Airport (SFO)**. Evidence: log step 4, screenshot `final_execution_6_dest_SFO_set.png` shows "Los Angeles (LAX) → San Francisco (SFO)"; results body header reads "San Francisco SFO".
- [x] CP4: Departure = **2027-04-18**. Evidence: screenshot `final_execution_8_departure_2027-04-18_picked.png` shows "April 2027" with day 18 highlighted (solid blue circle); departure textbox reads "Sun, Apr 18"; results URL contains `2027-04-18`. Button matched by regex `^Sunday, April 18, 2027` is unique to that year.
- [x] CP5: Return = **2027-04-25**. Evidence: screenshot `final_execution_9_return_2027-04-25_picked.png` shows the Apr 18→25 range highlighted with day 25 ringed; return textbox reads "Sun, Apr 25"; results URL contains `2027-04-25`.
- [x] CP6: Search submitted. Evidence: log step 10 — results URL `.../travel/flights/search?tfs=...LAX...SFO...2027-04-18...2027-04-25...`; log step 11 confirms body header "Los Angeles LAX | San Francisco SFO" + "Round trip" + "Apr 18 – 25, 2027" + "31 results returned. | Best | Cheapest | from $227".
- [x] CP7: Top "Best" departing flight = **Delta · 7:00 AM – 8:25 AM · 1 hr 25 min nonstop LAX–SFO · 72 kg CO2e (−20%) · $227 round trip**. Evidence: log step 12 and screenshot `final_execution_12_best_top_result.png`.
- [x] CP8: Module is import-safe. Evidence: `importlib`-loaded the file in a separate process from `/tmp`; completed in 59ms; no browser launched; `search_google_flights` is exposed at module top level.

# CLI completion gate

- [x] G1: `python final_runs/run_1/final_script.py` (no args) ran end-to-end and ticked CP0–CP7.
- [x] G2: `python final_runs/run_1/final_script.py --help` prints `--origin` (default LAX), `--destination` (default SFO), `--depart` (default 2027-04-18), `--return` (default 2027-04-25), each with a help string mirroring the docstring.

# Final Datum

> **LAX → SFO round-trip, Sun 2027-04-18 → Sun 2027-04-25 (1 passenger, Economy, USD)** — top "Best" result: **Delta · 7:00 AM – 8:25 AM · 1 hr 25 min nonstop · $227 round trip**. Cheapest fare on results page: from $227.

To re-run with different values:

```bash
.venv/bin/python outputs/google_flights_cli/final_runs/run_1/final_script.py \
    --origin SEA --destination JFK \
    --depart 2026-08-15 --return 2026-08-20
```
