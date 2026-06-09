# Task

search Google Flights for flights from SEA to JFK on 2026-08-15 to 2026-08-20

# Critical Points

- [x] CP1: Trip type is **Round trip**.
  - Evidence: `final_runs/run_1/screenshots/final_execution_2_trip_type_round_trip.png` shows the "Round trip" pill active in the form; log step 2 confirms the `combobox name="Change ticket type. Round trip"` resolved (match count = 1).

- [x] CP2: Origin = **Seattle-Tacoma International Airport (SEA)**.
  - Evidence: `final_execution_4_origin_SEA_set.png` shows "Seattle (SEA)" chip in the origin field; log step 3: "selected origin Seattle-Tacoma International Airport (SEA)"; results URL contains `SEA` (`...rwIBEgNTRUE...` decodes to `SEA` in the encoded query, and the results body header reads "Seattle SEA").

- [x] CP3: Destination = **John F. Kennedy International Airport (JFK)**.
  - Evidence: `final_execution_6_dest_JFK_set.png` shows "New York (JFK)" chip; log step 5: "selected destination John F. Kennedy International Airport (JFK)"; results URL contains `JFK` and body header reads "New York JFK".

- [x] CP4: Departure date = **2026-08-15**.
  - Evidence: `final_execution_8_departure_2026_08_15_picked.png` shows the calendar with the "August" column and the 15th highlighted (solid blue circle), departure textbox reads "Sat, Aug 15"; results URL contains `2026-08-15`. The button matched by regex `^Saturday, August 15, 2026` is unique to that year.

- [x] CP5: Return date = **2026-08-20**.
  - Evidence: `final_execution_9_return_2026_08_20_picked.png` shows the August column with the 15→20 range highlighted and the 20th circled; return textbox reads "Thu, Aug 20"; results URL contains `2026-08-20`.

- [x] CP6: Search submitted, results page loaded.
  - Evidence: `final_execution_11_results_page.png` shows the Google Flights results page with header "Seattle (SEA) ↔ New York (JFK), Sat, Aug 15 – Thu, Aug 20, Round trip" plus a populated "Top departing flights" list. Log step 12: results URL = `https://www.google.com/travel/flights/search?tfs=...` (encodes SEA, JFK, 2026-08-15, 2026-08-20). Log step 13 confirms "11 results returned. | Best | Cheapest | from $421".

- [x] CP7: Top "Best" result recorded.
  - Evidence: `final_execution_12_best_top_result.png` and log step 14: **Alaska, 7:00 AM – 3:29 PM, 5 hr 29 min nonstop SEA–JFK, 278 kg CO2e, $501 round trip** — first entry in the "Top departing flights" list with the "Best" tab selected.

# Final Datum

**Top "Best" result for SEA → JFK round-trip, depart Sat 2026-08-15, return Thu 2026-08-20 (1 passenger, Economy, prices in USD):**

> Alaska Airlines · 7:00 AM – 3:29 PM · 5 hr 29 min · Nonstop SEA–JFK · 278 kg CO2e (−22%) · **$501 round trip**

Cheapest fare shown on the results page: **from $421** (Cheapest tab).
