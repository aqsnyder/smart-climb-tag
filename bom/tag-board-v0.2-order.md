# Tag board v0.2: parts to populate 10 boards

Everything on the board BOM except the snap domes, for the 10 PCBWay v0.2 boards (`hw-v0.2`), all from **DigiKey**. Stock and prices checked on DigiKey **2026‑12‑18**; prices are cut tape at the order quantity and change daily. Order quantities are 10 boards plus spares: 12 of each IC and connector, more of the small passives where the next price break costs pennies. Machine‑readable copy: [`tag-board-v0.2-order.csv`](tag-board-v0.2-order.csv).

**About $168 in parts**, before shipping and tariffs. The AN54LV‑15 alone is $56.40.

## Read before ordering

- **AN54LV‑15: only 18 left**, and it's a DigiKey Marketplace listing (ships from the vendor with its own shipping charge and lead time). Order it first.
- **U2 changes part.** The LIS2DS12TR is **obsolete** at DigiKey with no stock. The **LIS2DTW12TR** has the same LGA‑12 2 × 2 land and pinout as our symbol (pin 5 NC, pin 7 RES to GND, 10 VDD_IO), runs from 1.62 to 3.6 V and is in stock. The board doesn't change. Firmware does: I²C address 0x18 with SA0 low (was 0x1E), and it uses the LIS2DW12 register set (Zephyr `lis2dw12` driver, *guess* that it binds unchanged: check at bring‑up). The LIS2DW12TR is the same die without the temperature sensor but has 0 at DigiKey (LCSC and Arrow have it).
- **Q1 changes part.** DMG2305UX‑7 has 0 stock. DMG3415U‑7 is a 20 V P‑FET in the same SOT‑23 G‑S‑D pinout with Vgs(th) of 1 V at most, so it turns on fully from a CR2450.
- **Murata caps.** Six of the schematic's Murata MPNs are obsolete or out of stock. The subs are the same value, size and voltage (C1/C2 come 0.85 mm thick instead of 1.25, which only helps the height map).
- **R2.** Fit the 2.2 Ω from the Good Display reference. The 3 Ω and 0.47 Ω lines are optional so you can try the Waveshare HAT's settings at bring‑up without another order.
- **Not ordered:** snap domes (100 on hand, need 40), C6/C7 crystal load caps (DNP), J5 Tag‑Connect pads, test points, JP1 (bridged).
- The v0.2 order had **no stencil**. U1 and U2 are land‑grid parts, so plan on paste and hot air or a hot plate.

## Order list

| Refs | Value | MPN | DigiKey | Need (10) | Order | $ each | $ line | Stock 12/18 |
|---|---|---|---|---|---|---|---|---|
| U1 | BLE module nRF54L15 | AN54LV-15 | [3271-AN54LV-15-ND](https://www.digikey.com/en/products/detail/raytac/AN54LV-15/27793700) | 10 | **12** | 4.70 @1 | 56.40 | 18 |
| U2 | Accelerometer | LIS2DTW12TR **(sub)** | [497-19047-1-ND](https://www.digikey.com/en/products/detail/stmicroelectronics/LIS2DTW12TR/9997310) | 10 | **12** | 1.773 @10 | 21.28 | 1,571 |
| J1 | FPC 24p 0.5 mm | FH34SRJ-24S-0.5SH(50) | [26-FH34SRJ-24S-0.5SH(50)CT-ND](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/FH34SRJ-24S-0-5SH-50/5132528) | 10 | **12** | 1.221 @10 | 14.65 | 20,754 |
| J2 | CR2450 + contact (side finger) | 122TR | [36-122CT-ND](https://www.digikey.com/en/products/detail/keystone-electronics/122TR/5872904) | 10 | **12** | 0.375 @10 | 4.50 | 484,139 |
| J3 | CR2450 - contact (centre spring) | 112TR | [36-112CT-ND](https://www.digikey.com/en/products/detail/keystone-electronics/112TR/4499393) | 10 | **12** | 0.324 @10 | 3.89 | 357,021 |
| Y1 | 32.768 kHz 9 pF | FC-12M 32.7680KA-AC3 | [SER4081CT-ND](https://www.digikey.com/en/products/result?keywords=SER4081CT-ND) | 10 | **12** | 1.35 @1 | 16.20 | 1,957 |
| Q1 | P-FET SOT-23 (EPD rail) | DMG3415U-7 **(sub)** | [DMG3415UDICT-ND](https://www.digikey.com/en/products/detail/diodes-incorporated/DMG3415U-7/2052768) | 10 | **12** | 0.332 @10 | 3.98 | 64,136 |
| Q2 | N-FET SC-70 (booster) | SI1308EDL-T1-GE3 | [SI1308EDL-T1-GE3CT-ND](https://www.digikey.com/en/products/detail/vishay-siliconix/SI1308EDL-T1-GE3/4876435) | 10 | **12** | 0.383 @10 | 4.60 | 1,676 |
| D1-D3 | Schottky 30 V SOD-123 | MBR0530T1G | [MBR0530T1GOSCT-ND](https://www.digikey.com/en/products/detail/onsemi/MBR0530T1G/918575) | 30 | **50** | 0.1364 @50 | 6.82 | 32,773 |
| L1 | 4.7 uH 0603 | MLZ1608M4R7WT000 | [445-6390-1-ND](https://www.digikey.com/en/products/detail/tdk/MLZ1608M4R7WT000/2465149) | 10 | **15** | 0.086 @10 | 1.29 | 1,402 |
| L2 | 10 uH 0805 (booster) | MLZ2012N100LT000 | [445-6762-1-ND](https://www.digikey.com/en/products/detail/tdk/MLZ2012N100LT000/2523500) | 10 | **15** | 0.073 @10 | 1.09 | 21,499 |
| C1,C2 | 47 uF 6.3 V X5R 0805 | GRM219R60J476ME44D **(sub)** | [490-13249-1-ND](https://www.digikey.com/en/products/detail/murata-electronics/GRM219R60J476ME44D/5877412) | 20 | **25** | 0.273 @10 | 6.83 | 62,837 |
| C3,C4,C17 | 4.7 uF 6.3 V X5R 0402 | GRM153R60J475ME15D **(sub)** | [490-13232-1-ND](https://www.digikey.com/en/products/detail/murata-electronics/GRM153R60J475ME15D/5877395) | 30 | **50** | 0.0562 @50 | 2.81 | 929,616 |
| C5,C20 | 100 nF 16 V X7R 0402 | GRM155R71C104KA88D | [490-3261-1-ND](https://www.digikey.com/en/products/detail/murata-electronics/GRM155R71C104KA88D/675947) | 20 | **100** | 0.0139 @100 | 1.39 | 11,354,145 |
| C10,C21 | 1 uF 10 V X5R 0402 | CL05A105KP5NNNC **(sub)** | [1276-CL05A105KP5NNNCCT-ND](https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL05A105KP5NNNC/3886734) | 20 | **50** | 0.0186 @50 | 0.93 | 1,303 |
| C11-C15 | 1 uF 25 V X5R 0603 | C1608X5R1E105K080AC **(sub)** | [445-5146-1-ND](https://www.digikey.com/en/products/detail/tdk/C1608X5R1E105K080AC/2093414) | 50 | **60** | 0.049 @50 | 2.94 | 625,710 |
| C16 | 1 uF 50 V X7R 0603 (VCOM) | CC0603KRX7R9BB105 **(sub)** | [311-2082-1-ND](https://www.digikey.com/en/products/detail/yageo/CC0603KRX7R9BB105/5883796) | 10 | **15** | 0.69 @1 (less at 10) | 10.35 | 218,160 |
| C18 | 4.7 uF 25 V X5R 0805 (pump) | C2012X5R1E475K125AB **(sub)** | [445-4116-1-ND](https://www.digikey.com/en/products/detail/tdk/C2012X5R1E475K125AB/1986842) | 10 | **15** | 0.171 @10 | 2.57 | 1,060,641 |
| R1 | 1 M 1% 0402 | RC0402FR-071ML | [311-1.00MLRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0402FR-071ML/726515) | 10 | **50** | 0.0168 @25 | 0.84 | 582,386 |
| R2 | 2.2 ohm 1% 0603 (booster current limit) | ERJ-3RQF2R2V **(sub)** | [P2.2AJCT-ND](https://www.digikey.com/en/products/detail/panasonic-industry/ERJ-3RQF2R2V/308066) | 10 | **15** | 0.091 @10 | 1.36 | 62,680 |
| R2 alt | 3 ohm 1% 0603 (HAT setting A) | RC0603FR-073RL | [13-RC0603FR-073RLCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0603FR-073RL/5918357) | 0 | **10** | 0.047 @10 | 0.47 | 13,755 |
| R2 alt | 0.47 ohm 1% 0603 (HAT setting B) | ERJ-3RQFR47V | [P.47AJCT-ND](https://www.digikey.com/en/products/detail/panasonic-industry/ERJ-3RQFR47V/308058) | 0 | **10** | 0.091 @10 | 0.91 | 44,908 |
| R3-R5 | 10 k 1% 0402 | RC0402FR-0710KL | [311-10.0KLRCT-ND](https://www.digikey.com/en/products/detail/yageo/RC0402FR-0710KL/726523) | 30 | **100** | 0.0168 @25 | 1.68 | 11,843,127 |
| | | | | | | | **167.78** | |

(sub) = substitute for the schematic's MPN, reason in the CSV `notes` column. The schematic MPN fields still name the original parts; update them (and `bom/parts.csv`) once these are fitted.

## DigiKey Quick Add

Paste into DigiKey's cart *Quick Add* / *Upload a list* box (quantity, part number). The AN54LV‑15 is a Marketplace part, so add it from its [product page](https://www.digikey.com/en/products/detail/raytac/AN54LV-15/27793700).

```
12, 497-19047-1-ND
12, 26-FH34SRJ-24S-0.5SH(50)CT-ND
12, 36-122CT-ND
12, 36-112CT-ND
12, SER4081CT-ND
12, DMG3415UDICT-ND
12, SI1308EDL-T1-GE3CT-ND
50, MBR0530T1GOSCT-ND
15, 445-6390-1-ND
15, 445-6762-1-ND
25, 490-13249-1-ND
50, 490-13232-1-ND
100, 490-3261-1-ND
50, 1276-CL05A105KP5NNNCCT-ND
60, 445-5146-1-ND
15, 311-2082-1-ND
15, 445-4116-1-ND
50, 311-1.00MLRCT-ND
15, P2.2AJCT-ND
10, 13-RC0603FR-073RLCT-ND
10, P.47AJCT-ND
100, 311-10.0KLRCT-ND
```

## Also needed to finish 10 tags (not on the PCB)

What's on hand comes from [`prototype-order.md`](prototype-order.md). Prices are from 12/10 and were not re‑checked.

| Part | Need for 10 | On hand | Buy | Link |
|---|---|---|---|---|
| 1.54" e‑paper raw panel (Waveshare 12561) | 10 | 3 (still in transit) | 7, or 9 with spares | [Waveshare](https://www.waveshare.com/1.54inch-e-paper.htm) |
| CR2450 cell | 10 | 5 | 5 | [Panasonic 5‑pack, Zoro](https://www.zoro.com/c/i/G902437796/) |
| D62‑N52 magnet, 4 per tag | 40 | 24 | 16, or 20 with spares | [K&J](https://www.kjmagnetics.com/d62-n52-neodymium-disc-magnet) |
| Steel disc, 8 per base | 80 | 100 | – | |
| M2 × 10 screw, 3 per tag | 30 | 50 | – | |
| Snap dome GX05300, 4 per board | 40 | 100 | – | |

## Ordered 2026‑12‑18

Aaron placed the cart above unchanged on 12/18 (9:30 AM CT), all 23 lines at the quantities listed. DigiKey Web ID **381063545**. The estimated tariff is settled when the order ships.

| Sales order | Lines | Shipped by | Method | Expected |
|---|---|---|---|---|
| 103665491 | 22 (everything except U1) | DigiKey, Thief River Falls MN | FedEx Ground | in stock, ships now |
| 103665490 | AN54LV‑15 × 12 | Raytac, New Taipei City TW (Marketplace) | Express | ships in ~14 days |

| Line | $ |
|---|---|
| Parts | 161.87 |
| Shipping (FedEx Ground 8.49 + Raytac Express 25.00) | 33.49 |
| Tariff (estimate) | 12.62 |
| Sales tax | 12.49 |
| **Total** | **220.47** |
