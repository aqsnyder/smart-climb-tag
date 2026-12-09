---
title: Cost targets
nav_order: 9
---

# Cost targets

{: .guess }
Every price on this page is a rough guess from memory of typical hobby and small‑batch pricing, not a quote. First task for a pricing pass: check each line on LCSC/DigiKey/Mouser and get a JLCPCB or similar assembly quote.

## Tag BOM at 500 units

| Item | Est. $ | Notes |
|---|---|---|
| 1.54" B/W e‑paper panel | 3.00–4.50 | Cheaper in volume direct from panel makers |
| Pre‑certified BLE module (nRF52832/nRF54L class) | 2.50–4.00 | Chip‑down saves ~$1–1.50 but costs certification |
| PCB, 2‑layer Ø55 mm, 1.0 mm | 0.30–0.60 | |
| Passives, FPC connector, P‑FET, load switch | 0.50–0.80 | |
| 4 tact switches + silicone membrane | 0.40–0.70 | Membrane needs a small tool |
| CR2450 + holder | 0.35–0.60 | |
| Ring magnet, about Ø30 × 3 mm | 0.20–0.50 |
| Accelerometer (LIS2DH12 class) | 0.40–0.90 | |
| Enclosure: front, back, door, lens, O‑ring | 1.50–3.00 | Injection moulded; MJF/SLS prints are ~$4–8 for pilots |
| Colour bezel ring | 0.10–0.25 | |
| SMT assembly + test + flashing | 1.00–2.00 | |
| **Tag total** | **≈ 10–17** | Target **≤ $15** (C‑1) |

## Base and accessories

| Item | Est. $ |
|---|---|
| Base (moulded cup) + stamped steel ring | 0.50–1.00 |
| Start chip (moulded) | 0.05–0.15 |
| NFC sticker (phase 3) | 0.10–0.20 |

## One‑off costs

| Item | Est. $ | When |
|---|---|---|
| Injection mould tooling, 3–4 simple parts, aluminium | 5k–15k | Only after the pilot proves the design |
| FCC/CE using module's modular approval (unintentional radiator testing, labelling) | 1k–5k | Before selling |
| Bluetooth SIG qualification / listing | ~ several thousand | Before selling with the Bluetooth name; check current fees |
| Prototype run: 30 tags, printed enclosures, JLC assembly | 600–1,200 | Pilot |

## Pricing sanity check

If a tag costs ~$13 to build, selling to gyms at **$30–40 per tag** (bases included), or as a subscription (hardware at cost + app/dashboard per month), leaves room for support and replacements. A medium gym with ~150 problems would spend ~$5k for a full set, compared with near zero for plastic tags. The value pitch has to be the setter time saved and the data, not the tag itself.

{: .question }
How many problems does Aaron's gym keep up, and how often do they reset? That sets the pilot size and the battery maths.
