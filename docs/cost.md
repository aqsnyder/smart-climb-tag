---
title: Cost
nav_order: 10
---

# Cost
{: .no_toc }

1. TOC
{:toc}

{: .important }
**Example parts, not a part selection.** Each line prices a *function* (display, BLE module, accelerometer…) using one example part so we can track rough cost before the board exists. Schematic and layout work is free to pick different parts; when it does, update `bom/parts.csv` to match. Display size (Q‑11) and module (Q‑18) are still open.

The data lives in [`bom/`](https://github.com/aqsnyder/smart-climb-tag/tree/main/bom) as CSV files, with a source URL and check date for every quoted price. `python3 bom/bom_cost.py` regenerates the tables below. Prices checked **2026‑12‑09**; screws, steel discs, lens film and adhesive re‑checked **2026‑12‑10**. Prototype order list (5 tags): [`bom/prototype-order.md`](https://github.com/aqsnyder/smart-climb-tag/blob/main/bom/prototype-order.md).

## Pilot: 25 tags

Aaron orders bare boards from PCBWay, reflows them himself and prints the shells, button caps and bases from filament he already has. So this counts boards, components, magnets and cells only. Parts are bought for 28 sets (25 + 10% spares). Bought mechanical parts (magnets, steel discs, screws, snap domes, lens sheet, adhesive) are included; printed parts are not. Part names match the Onshape model's hardware list where it has one.

| Function | Example part | Qty | $ each | $ / tag | Basis |
|---|---|---|---|---|---|
| E‑paper 1.54" B/W, SSD1681 class | Good Display GDEY0154D67 | 1 | 4.28 | 4.28 | quoted (buy‑lcd.com, 0 in stock on check) |
| E‑paper boost parts (L, FET, diodes, caps) | per panel datasheet | 1 set | 0.40 | 0.40 | *guess* |
| BLE module, nRF, pre‑certified | Raytac AN54LV‑15 (nRF54L15), chosen 12/10 (D‑18) | 1 | 7.00 | 7.00 | *guess* (not yet quoted) |
| Accelerometer with INT | ST LIS2DS12TR | 1 | 0.63 | 0.63 | *guess* (LIS2DH12 price) |
| CR2450 contacts on the PCB bottom (side finger on the can + centre spring; cell loads through the door) | Keystone 122 (+) and 112 (−) | 2 | 0.15 | 0.30 | *guess* |
| CR2450 cell | Panasonic CR2450 bulk | 1 | 1.32 | 1.32 | quoted (Battery Junction, 100 min) |
| 5 mm metal snap domes (D‑16) | Snaptron GX05300 | 4 | 0.38 | 1.52 | quoted (DigiKey Marketplace @100) |
| FPC connector 24p 0.5 mm | Hirose FH34SRJ‑24S‑0.5SH(50) | 1 | 0.15 | 0.15 | *guess* |
| E‑paper rail switch (P‑FET; no reverse‑polarity FET) | Diodes DMG2305UX‑7 | 1 | 0.06 | 0.06 | *guess* |
| Bulk caps on the cell | 2 × Murata 47 µF 0805 | 1 | 0.25 | 0.25 | *guess* |
| Other passives, 32 kHz crystal | misc | 1 | 0.30 | 0.30 | *guess* |
| Disc magnets 3/8 × 1/8 in N52 (tag) | K&J D62‑N52 | 4 | 0.92 | 3.68 | quoted (K&J, 1–24 price) |
| Steel discs (base; magnets if the pull test is weak) | 2 × Amazing Magnets ZNSD063C (3/8 × 1/16 in, zinc) stacked per pocket | 4 | 0.26 | 1.04 | quoted (Amazing Magnets, 100‑pack) |
| Shell screws M2 × 10, thread‑forming | Zoro Select 1PU89, pan head, Torx T5, zinc (3 since Onshape V11) | 3 | 0.38 | 1.14 | quoted (Zoro, 25‑pack) |
| Wall screw for the base | #10 × 1‑1/4 in flat head | 1 | 0.10 | 0.10 | *guess* |
| **Parts per tag** | | | | **22.17** | $9.19 of it guessed |

| Batch cost | $ |
|---|---|
| Parts for 28 sets | 621 |
| PCBWay boards (30 pcs, ~Ø55 mm, 2‑layer, 1.0 mm) + DHL | 60 *guess* |
| Stencil | 20 *guess* |
| Distributor + Good Display shipping | 65 *guess* |
| Extra panels and modules for rework | 30 *guess* |
| Polycarbonate lens film (Zoro) + 3M 468MP sheets (CS Hyde) for lens frames | 25 |
| Snaptron shipping | 15 |
| **Pilot total** | **≈ 835** (≈ $33 per working tag) |

{: .guess }
Run the PCBWay instant quote once the board outline exists; the board, stencil and shipping lines are the biggest unknowns after the panel.

## Production: a set of 100 tags

Assumes runs of 1k+ tags, moulded plastics and turnkey assembly. Parts at 1k+ prices; quoted where a distributor lists a 1k break, otherwise guessed.

| | $ / tag |
|---|---|
| Parts (same functions as above, 1k+ prices; generic bulk magnets) | 12.62 |
| Bare PCB | 0.40 *guess* |
| SMT assembly, flashing, test | 1.50 *guess* |
| Moulded shells, door, lens, O‑ring | 2.00 *guess* |
| Button caps, bezel ring, base, packing | 1.15 *guess* |
| **Per tag** | **≈ 17** |
| **Set of 100** | **≈ $1,767** |

Biggest levers, roughly in order:
- **BLE module (~$4.90).** Chip‑down nRF52805/nRF54L05 would save roughly $2–3 a tag but means RF layout and our own certification (D‑8). nRF54L15 modules (Fanstel BM15M, Raytac AN54LV‑15) are about $5 at 1k, similar to nRF52832 modules.
- **Display (~$3 guess).** A direct 1k quote from Good Display or another ESL panel maker could be well under this.
- **Magnets and domes (pilot).** K&J magnets ($3.68 a tag) and Snaptron domes ($1.52) are premium sources; generic N52 discs and AliExpress domes would cut about $4 a tag from the pilot.
- **Coin cell (~$1.13).** Buying direct from a cell maker at volume is often half that.
- **Base discs.** Steel discs in the base (chosen 12/09) are already counted; assembly costs are worth quoting.

This is above the ≤ $15 target in C‑1; the module and panel quotes decide whether we hit it.

## One‑off costs

| Item | Est. $ | When |
|---|---|---|
| Injection mould tooling, 3–4 simple parts, aluminium | 5k–15k | Only after the pilot proves the design |
| FCC/CE using module's modular approval (unintentional radiator testing, labelling) | 1k–5k | Before selling |
| Bluetooth SIG qualification / listing | ~ several thousand | Before selling with the Bluetooth name; check current fees |
| Pilot: 25 tags, self‑reflowed, printed enclosures | ≈ 835 | See above |

## Pricing sanity check

If a tag costs ~$17 to build, selling to gyms at **$30–40 per tag** (bases included), or as a subscription (hardware at cost + app/dashboard per month), leaves room for support and replacements. A medium gym with ~150 problems would spend ~$5k for a full set, compared with near zero for plastic tags. The value pitch has to be the setter time saved and the data, not the tag itself.

{: .question }
How many problems does Aaron's gym keep up, and how often do they reset? That sets the pilot size and the battery maths.
