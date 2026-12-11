---
title: Open questions
nav_order: 11
---

# Open questions

Answer these before or during the prototype. Record answers in [Decisions](decisions.html).

## For the gym and its setters

| ID | Question | Why it matters |
|---|---|---|
| Q‑1 | How many problems are up at once, and how often is each zone reset? | Pilot size, cost, battery maths |
| Q‑2 | What screws and drivers do setters use for screw‑on holds and tags today? | Base hole size, countersink angle (P‑1) |
| Q‑3 | Do they grade with V‑scale, Font, or colour circuits with ranges? | Grade scale table, screen layout (F‑9) |
| Q‑4 | How are start holds marked today (tape, chips, nothing)? Would start chips help or annoy? | Pair tags vs chips decision |
| Q‑5 | Where do tags go today (by the start, on a strip at the base of the wall)? | Mounting height, button reach |
| Q‑6 | Do climbers carry phones on the mat? | On‑tag vs phone voting emphasis |
| Q‑7 | Are tags stolen or knocked off often? | Security screw (P‑8) |
| Q‑8 | Do they want setter stats (sandbag index), or is that politically awkward? | App feature priority |
| Q‑9 | Do several setters need shared history across phones in v1? | Backend timing |
| Q‑10 | Do they wipe or wash the walls and tags? With what? | Sealing level |

## Technical

| ID | Question | How to answer |
|---|---|---|
| Q‑11 | Is a 1.54" grade glyph readable at 3 m, or do we need 2.13"/2.9"? | Print mock screens at 1:1, tape to the wall, look from the mat |
| Q‑12 | Real current draw for advertising + partial refresh on the chosen panel? | Power Profiler Kit on the breadboard prototype |
| Q‑13 | Does a CR2450 hold voltage through a refresh at 30% charge, at gym temperature? | Bench test with a part‑drained cell |
| Q‑14 | Does BLE range hold through a wall of plywood and steel frame (tags on the far side of a cave)? | Walk test with a dev kit |
| Q‑15 | Do the ring magnet or the steel ring detune the module antenna? | Compare RSSI with and without the base |
| Q‑16 | Vote cooldown: 15 s, 60 s, or per‑session? | Pilot data + climber feedback |
| Q‑17 | Median vs trimmed mean for the community figure? | Simulate with pilot votes |
| Q‑18 | ~~nRF52832 module vs nRF54L module?~~ Answered 12/10: Raytac AN54LV‑15 (nRF54L15), see [D‑18](decisions.html) | |

## Product / business

| ID | Question |
|---|---|
| Q‑19 | Is this a one‑gym project or a product to sell to other gyms? (changes certification and moulding timing) |
| Q‑20 | Is there an existing product with on‑wall screens to learn from or avoid? Quick market search needed. |
| Q‑21 | Licence: open hardware/firmware, or closed? |
