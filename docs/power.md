---
title: Electronics & power
nav_order: 6
---

# Electronics & power
{: .no_toc }

1. TOC
{:toc}

## Block diagram

```mermaid
flowchart LR
    BAT[CR2450<br/>3 V coin cell] --> RP[Reverse‑polarity<br/>P‑FET] --> CAP[220 µF<br/>bulk cap]
    CAP --> MCU[BLE SoC module<br/>nRF52 / nRF54L]
    CAP --> EPD[E‑paper panel<br/>SSD1681‑class driver]
    MCU -- SPI + BUSY/RST/DC --> EPD
    MCU -- GPIO + wake --> BTN[4 sealed buttons]
    MCU -- I2C/SPI + INT --> ACC[Accelerometer<br/>LIS2DH12 class]
    MCU -- ADC / VDD sense --> BAT
    MCU --- SWD[Tag‑Connect SWD pads]
```

The e‑paper power rail should be switched by a load switch or a GPIO‑driven P‑FET, so the panel's driver draws nothing between refreshes.

## Display

E‑paper is the clear pick: zero power to hold an image, readable under gym lighting at any angle, and it is what electronic shelf labels (ESLs) use for exactly this "show a number for years on a coin cell" job.

| Candidate | Resolution | Pros | Cons |
|---|---|---|---|
| 1.54" B/W, SSD1681‑class (e.g. GoodDisplay GDEY0154D67) | 200 × 200 | Square suits a round puck, partial refresh, cheap, widely stocked | Grade glyph ~15 mm max: check 3 m legibility |
| 2.13" B/W | 250 × 122 | Larger grade text in landscape | Wants a rounded‑rect body, not a puck |
| 2.9" B/W | 296 × 128 | Very readable | Larger body, ~ +$2 |
| 3‑colour (B/W/R) or 4‑colour | same sizes | Colour accent | Full refresh ~15 s, no partial refresh: bad for voting UI |

{: .decision }
Prototype with a 1.54" B/W panel with partial refresh. Order a 2.13" too and test both at 3 m in the gym before freezing the enclosure.

## MCU / radio

Aaron already works with nRF parts and Zephyr, so stay in that ecosystem.

| Option | Notes |
|---|---|
| **Pre‑certified module** with nRF52832 / nRF52833 (e.g. Raytac MDBT42Q class) | Fastest path to FCC/CE via modular approval (C‑3). Plenty of flash for votes + MCUboot DFU. |
| nRF54L05 / L10 module | Newer, lower sleep and radio current, cheaper per chip. Check module availability and NCS maturity. |
| Chip‑down nRF52805 / nRF52810 | Cheapest BOM, but needs RF layout and your own certification. Only at volume. |

{: .guess }
Module prices of ~$2.50–4 at 500 pcs and chip‑down savings of ~$1 are rough guesses. Get quotes before choosing.

## Power budget (estimate)

Assumptions: 40 climber interactions per day, each causes ~4 partial refreshes; one full refresh per night to clear ghosting; BLE advertising every 2 s.

| Load | Assumption | mAh / day |
|---|---|---|
| Sleep (RTC, RAM retention, button wake) | 2 µA × 24 h | 0.05 |
| Advertising, 3 channels, 0 dBm, every 2 s | ~7 µA average | 0.17 |
| Accelerometer, low‑power mode, motion wake | ~1 µA (guess) | 0.02 |
| Partial refreshes | 160 × 0.5 s × 4 mA | 0.09 |
| Full refresh | 1 × 3 s × 4 mA | 0.003 |
| Setter connections | ~1 min/week | ~0 |
| **Total** | | **≈ 0.33** |

| Battery | Usable capacity (derated ~70%) | Estimated life |
|---|---|---|
| CR2032 | ~160 mAh | ~1.4 years |
| **CR2450** | ~430 mAh | **~3.8 years** |
| CR2477 | ~700 mAh | ~6 years (thicker) |
| 150 mAh LiPo | ~130 mAh between charges | ~14 months |

{: .guess }
All current figures here are rough, from typical nRF52 and SSD1681 numbers. Measure on the prototype with a Power Profiler Kit before trusting the life estimates. Advertising interval is the biggest lever: 1 s doubles that line; 4 s halves it.

Notes:
- Coin cells sag under pulse load; the 220 µF bulk cap carries the e‑paper and radio peaks. Measure the voltage dip during a refresh on a half‑used cell.
- Stop advertising when the gym is closed (time‑based schedule, synced by the app) to save ~30%.

## On/off and ship mode

There is no power switch (D‑17). The e‑paper holds its image with no power and the SoC sleeps at a few µA between presses and adverts, so "off" buys almost nothing on the wall. A switch would also be one more hole for chalk and one more thing for setters to forget.

Ship mode covers storage, shipping and tags pulled at reset:

- **Enter:** hold **✓ + ▼ for 5 s**. The tag draws an "Off" screen (with tag ID and battery level), powers down the accelerometer and EPD rail, stops advertising and goes to nRF System OFF with GPIO wake on the buttons. The "Off" image stays on the e‑paper, so you can tell an off tag from a dead one.
- **Wake:** hold **any button for 2 s**. System OFF wakes on the first edge; firmware checks the button is still held 2 s later and goes straight back to System OFF if not, so a knock in a bin doesn't wake it.
- **First power‑up:** tags ship with a plastic pull‑tab between the cell and its contact, so nothing drains before install. Pull the tab, the tag boots to Unassigned.
- The setter app can also send a tag to ship mode over a signed GATT write (later; not in the protocol yet).

{: .guess }
System OFF current on nRF52 is ~0.4 µA plus leakage, so a CR2450 should lose well under 1% a year in ship mode. The 5 s and 2 s holds are first guesses to tune on the prototype.

## Charging options

| Option | Setter effort | Cost | Verdict |
|---|---|---|---|
| **A. Primary CR2450, quarter‑turn door** | Swap a cell every ~2–4 years per tag, 30 s each | Lowest | **Recommended**: "easy to charge" becomes "never charge" |
| B. LiPo + pogo pins, 10‑slot charging dock | Dock tags during reset, about once a year | + ~$2/tag, + dock | Good if the gym dislikes buying coin cells |
| C. Qi wireless | Same as B | + ~$3–4/tag, thicker | Not worth it for this duty cycle |
| D. USB‑C port | Cable per tag | + ~$0.5, seal problem | Ports collect chalk; avoid |
| E. Small solar cell + supercap | None | + ~$2, needs good light | Interesting for a v2; indoor light may be too low |

{: .decision }
Go with **A** for v1. The tag reports battery level in its advertising, the app lists low tags, and swapping a cell fits naturally into reset night when tags are off the wall anyway. Keep the PCB footprint compatible with a LiPo + charger variant (option B) in case setters ask for it.

## PCB notes for the KiCad session

- 2‑layer, ~Ø55 mm round board, 1.0 mm thick to save height.
- Module antenna at the top edge, clear of the coin cell, magnets and any metal in the base; keep‑out per the module datasheet.
- E‑paper FPC connector (24‑pin, 0.5 mm) at the top edge; the panel folds over the board.
- Tag‑Connect TC2030 pads for SWD; test points for VBAT, VDD and the EPD rail.
- Reverse‑polarity protection on the battery (P‑FET, no diode drop).
- Coin cell contacts (Aaron 12/09): no SMD holder. The CR2450 loads through the battery door, negative face up, 1.0 mm below the board. Put a centre spring contact on the negative face and a side finger on the can wall (positive) on the PCB bottom. A reversed cell touches only positive, so it can't short. Part not chosen; see `mechanical/ecad/board_interface.json`.
- Mounting holes / bosses come from the enclosure CAD.
