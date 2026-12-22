# Prototype hardware order: 5 tags (V15)

Bought parts for about five prototype tags plus spares, checked **2026‑12‑10** (US shipping, small packs). These are candidate parts, not a final selection: the board layout is not locked to them. Board‑side parts (BLE module, FPC connector, spring contacts, passives) wait for the schematic.

| Part | For 5 tags | Order | Vendor | Price | Link |
|---|---|---|---|---|---|
| E‑paper 1.54" B/W 200×200 raw panel (HINK‑E0154A05, SSD1681 class) | 5 | 7 (panels crack) | Waveshare | $5.99 ea → $41.93 | [1.54inch e‑Paper](https://www.waveshare.com/1.54inch-e-paper.htm) |
| Bench driver for the raw panel (24‑pin FFC adapter, SPI header) | 1 | 1 | Waveshare | $9.99 | [e‑Paper Driver HAT](https://www.waveshare.com/e-paper-driver-hat.htm) |
| Disc magnet D62‑N52, 3/8 × 1/8 in (tag) | 20 | 30 (spares + base pull test) | K&J Magnetics | $0.92 ea → $27.60 | [D62‑N52](https://www.kjmagnetics.com/d62-n52-neodymium-disc-magnet) |
| Steel disc 3/8 × 1/16 in, zinc, stack 2 per pocket (base) | 40 | 100 (one pack) | Amazing Magnets | $0.13 ea → $13.00 | [ZNSD063C](https://amazingmagnets.com/ZNSD063C-Zinc-plated-steel-disc) |
| M2 × 10 thread‑forming screw for plastic, pan head, T5 | 15 | 25 (one pack) | Zoro | $9.59 | [Zoro Select 1PU89](https://zoro.com/zoro-select-thread-cutting-screw-m2-x-10-mm-trivalent-clear-chromate-zinc-steel-pan-head-torx-drive-25-pk-1pu89/i/G0593013) |
| 5 mm metal snap dome GX05300 | 20 | 100 (lowest break) | Snaptron via DigiKey Marketplace | $37.99 + $14.99 ship | [GX05300](https://www.digikey.com/en/products/detail/snaptron/GX05300/20376493) |
| PORON microcellular urethane foam, 1/32 in, 12 × 12 in | 5 pads | 1 sheet | Zoro | $9.19 | [Zoro Select ZUSA‑MCP‑93](https://www.zoro.com/zoro-select-foam-sheet-microcellular-12-in-w-12-in-l-132-in-thick-black-zusa-mcp-93/i/G4034484/) |
| Clear polycarbonate film 0.030 in, 24 × 24 in (lens) | 5 | 1 sheet | Zoro | $12.39 | [Zoro Select PF‑PC‑73](https://www.zoro.com/zoro-select-colorless-polycarbonate-film-stock-24-l-x-24-w-x-0030-thick-bulk-pf-pc-73/i/G1575061/) |
| 3M 468MP adhesive sheet, 12 × 12 in, 0.005 in (lens frame) | 5 frames | 2 sheets | CS Hyde | $6.12 ea → $12.24 | [3M‑468MP‑12x12](https://cshyde.com/item/3d-printing-materials/ategories-3d-printing-materials-3m-adhesive-sheets/3m-468mp-13) |
| CR2450 coin cell, Panasonic | 5 | 10 (2 × 5‑pack) | Zoro | $17.85 / 5 → $35.70 | [Panasonic CR2450 PK5](https://www.zoro.com/c/i/G902437796/) |
| #10 × 1‑1/4 in flat head wood screw (wall) | 5 | from the gym's stock | hardware store | – | – |

**About $225 before shipping** (Waveshare ships from China; K&J, Amazing Magnets, Zoro and Uline ship from the US).

Notes
- **E‑paper:** Good Display GDEY0154D67 (the cost model's example part) and Adafruit 4196 were both out of stock on 12/10. The Waveshare panel is the part named in the Onshape model. Its FPC is 24‑pin 0.5 mm, so the Driver HAT's FFC adapter lets you drive it from the nRF52840 DK before a board exists.
- **Foam:** 1/32 in (0.79 mm) is thinner than the 1.0 mm in the CAD, so it compresses to 0.6 mm by only ~24 %. Fine for a first fit; stack two layers or source 0.04 in PORON if the panel rattles.
- **Steel discs:** no 10 × 3 mm steel disc found in small packs, so two 1/16 in discs per 1/8 in pocket. The magnets order includes spares to swap in if the pull test is weak.
- **Screws:** zinc, not black oxide; McMaster's PT‑style range has no M2. PT‑style M2 × 0.89, pan head 3.5 × 1.3, blunt point. Spec pilot is 1.65 mm; the CAD pilot is 1.7 mm. Modelled as bought since Onshape V29.
- **Domes:** ship from Snaptron in about 14 days. 100 is the smallest price break and also covers the 25‑tag pilot.
- **Adhesive:** one 12 × 12 in sheet gives ~60 lens frames; cut whole frames with a knife or a Cricut instead of slitting strips. Uline's 468MP rolls have a 6‑roll minimum.
- **Stock not shown:** Zoro pages hide stock without sign‑in, and CS Hyde lists no stock (3‑day lead time). Snaptron (7,000), K&J (in stock), Amazing Magnets (299) and Waveshare (add to cart) showed stock.

## Ordered 2026‑12‑10

Aaron placed these orders on 12/10. Totals include shipping and tax.

| Vendor | Order no. | Items | Qty | Items $ | Total $ | Expected |
|---|---|---|---|---|---|---|
| Waveshare | Proforma 261210‑211405‑E0 | 1.54" raw panel (SKU 12561), e‑Paper Driver HAT (SKU 13512) | 3 + 1 | 27.96 | 37.96 | Registered air mail from China |
| K&J Magnetics | 1614296 | D62‑N52 magnets | 24 | 22.08 | 29.76 | USPS |
| Amazing Magnets | 228308 | ZNSD063C steel discs | 100 | 13.00 | 25.21 | – |
| DigiKey Marketplace (Snaptron) | Web ID 380588765 / SO 103491589 | GX05300 snap domes | 100 | 37.99 | 56.16 | Ships in ~14 days |
| Zoro | WB2918997698 | M2 × 10 screws 25‑pack, PORON 1/32" sheet, PC film 0.030" | 2 + 1 + 1 | 40.76 | 46.50 | Dec 14; foam Dec 28 |
| CS Hyde | (online order, 12/10) | 3M 468MP 12 × 12 in sheet | 1 | 6.12 | 28.27 (shipping is an estimate) | 3 business days |
| Amazon | 111‑4619988‑1441855 | Philips CR2450 5‑pack | 5 | 10.59 | 10.59 | Dec 11 |
| **Total** | | | | **158.50** | **234.45** | |

Differences from the list above:
- **E‑paper panels: 3 ordered, list says 7.** That covers 3 tags with no spares; order 2–4 more for 5 tags.
- **Magnets: 24 ordered, list says 30.** That is 20 for the tags plus 4 spares, but not enough to swap magnets into the bases if the steel‑disc pull test is weak.
- **Screws:** 2 packs (50). Inferred from the Zoro subtotal ($9.59 × 2 + $9.19 + $12.39 = $40.76); the confirmation doesn't itemise.
- **3M 468MP:** 1 sheet, not 2. One sheet still gives ~60 frames.
- **CR2450:** one Philips 5‑pack from Amazon instead of 2 Panasonic 5‑packs from Zoro: one cell per tag, no spares.
- **Wall screws:** not ordered; use the gym's stock.

## Ordered 2026‑12‑12: tag boards (PCBWay)

Aaron paid on 12/12 (8:34 PM ET). Bare boards only: no assembly, no stencil. The order is board **v0.2** (PR 22, `main` at `309f931`); v0.1 was never ordered because J1 was mirrored. Fab data and the settings used are in [`hw/tag-board/mfg/v0.2/`](../hw/tag-board/mfg/v0.2/PCBWAY-ORDER.md); the git tag for this order is `hw-v0.2`.

| Item | Product no. | Spec | Qty | Build | Est. ship / arrival |
|---|---|---|---|---|---|
| Tag board v0.2, `tag-board_v0.2_pcbway_gerbers.zip` | W734828ASI31 | 66 mm round, 2 layers, FR‑4 TG130, 1.0 mm, ENIG 1U", 1 oz, green / white, tented vias | 10 | 3–4 days | ships ~12/17, arrives ~12/20 |

| Line | $ |
|---|---|
| Boards | 49.32 |
| DHL DTP (2–4 business days, duties prepaid) | 31.16 |
| 3 % member discount | −1.48 |
| Bank handling fee | 4.98 |
| Duty & tax (prepaid at PCBWay's 30–73 % tariff rate) | 17.94 |
| DTP service fee | 7.00 |
| **Paid** | **108.92** |

The quote on 12/12 was $74.39 with plain DHL. Checkout only offered DHL as DTP (duties prepaid), which added the duty, the DTP fee and the bank fee.

## To order 2026‑12‑19: tape to hold the snap domes

The GX05300 domes aren't soldered: each sits on its SW1–SW4 pad pattern and is held by a strip of tape over the top. Nothing on hand fits that job (the 3M 468MP sheet is an unbacked transfer adhesive). Polyimide tape is the usual dome retainer: thin, tough, and it doesn't creep.

| Part | Need | Order | Vendor | Price | Link |
|---|---|---|---|---|---|
| Kapton polyimide tape, 1 mil film, silicone adhesive, 1/2 in × 36 yd, amber | 40 domes (10 boards × 4) | 1 roll | CS Hyde via Amazon | *guess* under $15 (not checked) | [CS Hyde Kapton 1/2 in × 36 yd](https://www.amazon.com/CS-Hyde-Kapton-Silicone-Adhesive/dp/B000RELQ34) |

Notes
- One 6–8 mm square per dome, so a 36 yd roll is far more than needed; 1/2 in width lets one strip cover a dome with margin.
- Alternative if that listing is slow: [TekLine 1/2 in × 36 yd, 1 mil](https://www.amazon.com/TekLine-Premium-Kapton-36yds-Polyimide/dp/B0049KTIAU).
- Not ordered yet. Update this section with the order number and date once Aaron orders.
