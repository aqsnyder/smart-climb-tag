# Tag board

The PCB inside the tag: nRF54L15 module, 1.54" SSD1681 e‑paper on a 24‑pin FPC, CR2450 on contacts on the bottom, four snap domes on the top edge, accelerometer. KiCad 10 project laid out by [kicad-project-template](https://github.com/aqsnyder/kicad-project-template).

## How the files are made

| Step | Command |
|---|---|
| Board outline, holes, rule areas, height map from Onshape | `python3 mechanical/ecad/apply_to_kicad.py` in KiCad's Python (see `mechanical/ecad/README.md`) |
| Schematic sheets 3–6 | `kipy hw/tag-board/scripts/draw_schematic.py` (regenerates power, mcu, display, sensors; edit the script, not the sheets) |
| Architecture diagram | `architecture/tag-board_architecture.py` (`python3 hw/tools/archdiagram.py <it>` checks it; frontpages.py puts it on page 2). Change it with the schematic. |
| Front pages (cover, architecture, mechanical, revisions) | `python3 hw/tools/frontpages.py hw/tag-board` (needs Arial Narrow or Liberation Sans Narrow, and Chrome or Edge, for the architecture drawing) |
| Title-block logo | `python3 hw/logo/make_logo.py` (renders `hw/logo/title-logo.svg` into the drawing sheets) |
| Custom footprints and 3D models (module, snap dome, FH34 envelope) | `python3 hw/lib/custom/make_parts.py` (needs `cadquery`) |
| Parts and nets into the board, then the fixed placements | `kicad-cli sch export netlist --format kicadsexpr -o /tmp/tag.net hw/tag-board/tag-board.kicad_sch`, `kipy hw/tag-board/scripts/import_netlist.py /tmp/tag.net`, `kipy mechanical/ecad/apply_to_kicad.py hw/tag-board/tag-board.kicad_pcb --place` (or Update PCB from Schematic in the GUI, then the last command) |
| Free parts onto the board | `kipy hw/tag-board/scripts/place_parts.py` (positions in the interface frame, with the reasons; passive designators go to Fab) |
| Height check against the CAD keep-outs | `kipy hw/tag-board/scripts/check_heights.py` (courtyards vs `height_keepouts` in `board_interface.json`; DRC can't see heights) |
| Routing (first pass) | `kipy hw/tag-board/scripts/route_board.py prep /tmp/tag-board.dsn`, then Freerouting 1.9.0 headless (`xvfb-run -a java -jar freerouting-1.9.0.jar -de /tmp/tag-board.dsn -do /tmp/tag-board.ses -mp 100 -mt 1`), then `kipy hw/tag-board/scripts/route_board.py import /tmp/tag-board.ses` (GND pours both layers, stitching vias). The script header lists what it changes in the DSN and why. |
| Loop inductance of the switching loops | `kicad-loop-check hw/tag-board/tag-board.kicad_pcb` ([kicad-loop-check](https://github.com/aqsnyder/kicad-loop-check), needs `fasthenry`; loops in `tag-board.loops.toml`). About 3 minutes. Not in CI yet: no limits are set. |
| Board STEP for the Onshape PCB assembly | `kicad-cli pcb export step --subst-models --grid-origin -f -o hw/export/tag-board.step hw/tag-board/tag-board.kicad_pcb`: tag centre at x = y = 0, board bottom at z = 0, so it goes into Onshape 12.0 mm up (`board.z_bottom`). Every part has a model; the Keystone contacts and FH34 are envelopes (vendor STEPs aren't redistributable). |
| Checks | ERC, DRC, `kicad-part-importer --check-3d` in `hw/lib`, `python3 hw/tools/check_copies.py` |

View and print the sheets with the Altium theme (`python3 hw/theme.py install`; `kicad-cli sch export pdf --theme Altium_Theme`): the net-class wire colours and the callout boxes are drawn for it.

In a cloud session `kipy` and `kicad-cli` run inside the `kicad/kicad:10.0-full` Docker image (see CLAUDE.md, *ECAD tools*).

## Part choices

Parts were picked on engineering merit; `bom/parts.csv` follows them. Values marked *guess* still need a datasheet or a bench check.

| Ref | Part | Why |
|---|---|---|
| U1 | Raytac AN54LV‑15 (nRF54L15, chip antenna) | 1.5 mm tall, fits the 1.6 mm top‑side height limit; pre‑certified (D‑18, Aaron 12/10). Antenna end at the board edge, no copper under it (keep‑out in the footprint). |
| L1 | TDK MLZ1608M4R7WT000, 4.7 µH 0603 | DC/DC inductor between DCC and DECD per the Raytac reference. DECD's 2.2 µF is inside the module. |
| Y1 | Epson FC‑12M 32.768 kHz | LFXO for the BLE sleep clock. Uses the nRF54L15's internal load caps; C6/C7 footprints are DNP in case the CL doesn't match (*guess*). |
| U2 | ST LIS2DS12TR | Aaron's pick (12/10). Orientation (6D) interrupt for the 90° screen and button rotation (D‑13) and tilt in install mode; ultra‑low‑power mode under 1 µA, a Zephyr driver exists. Chosen over the BMA456 (~13 µA) and the LIS2DW12 (out until Dec 28). I²C at 0x1E on P1.11/P1.12, INT1/INT2 on P1.13/P1.14. Symbol drawn on ST's stock layout; the LIS2DH12 fits the same land but its pins 5 and 7 differ. |
| J1 | Hirose FH34SRJ‑24S‑0.5SH(50) | 24‑pin 0.5 mm back‑flip FPC, 1.0 mm tall, bottom contacts. Sits on the board bottom where the interface file puts it; the panel tail comes through the PCB slot. |
| Q2, L2, D1–D3, R2, R5, C10–C18 | Si1308EDL, 10 µH, 3 × MBR0530, 3 Ω, 10 kΩ, 1 µF caps, 4.7 µF pump cap | SSD1681 gate‑voltage booster per the Good Display reference circuit, values read off the Waveshare e‑Paper Driver HAT schematic (12/11): L2 10 µH, C18 4.7 µF 25 V pump cap, R5 10 kΩ GDR pull‑down (holds Q2 off while the panel is unpowered), cap ratings 10 V (VDD), 25 V (VSH, VGH, VSL, VGL), 50 V (VCOM). R2 sets the current limit: the HAT fits 3 Ω (setting A) or 0.47 Ω (B) per panel; 3 Ω is drawn until the setting for this panel is confirmed. |
| Q1, R1 | Diodes DMG2305UX‑7 + 1 MΩ | Switches the panel rail (+EPD) off between refreshes. EPD_PWR_N low = panel on. No reverse‑polarity FET: the door only takes the cell one way up. Firmware drives every EPD line low before switching the rail off, so the panel isn't back‑powered. |
| JP1, TP6, TP1 | Solder jumper (bridged), test points | Cell current: cut JP1 and put the meter across TP6 (VBAT) and TP1 (+BATT). Not in the BOM. |
| C1, C2 | 2 × Murata 47 µF 0805 | Bulk on the cell for refresh and radio peaks. Size is a *guess* (Q‑13). |
| J2, J3 | Keystone 122 (+, side finger on the can), 112 (−, centre spring) | Keystone's catalog pair for CR2450. Pads from catalog p.38: 122 1.4 × 4.0, 112 3.56 × 4.0, 11.4 mm between the inner pad edges, 112 centred under the cell. Models are envelopes fitted to the vendor STEPs (those are SnapMagic‑licensed, no redistribution). The 122's arm is drawn as fitted on the CR2450 can; the 112 is at free height, so its overlap with the cell in the Onshape check is the preload. Onshape V20 fits them: the cell now sits 0.6 mm under the board (0.4 mm preload on the 112, *guess* at the right working height) and the back shell has a pocket for the 122 finger at 135°. `apply_to_kicad.py --place` puts J3 on the cell centre and J2 at 135°. |
| SW1–SW4 | Snaptron GX05300, 5 mm 4‑leg domes | Buttons at the edge midpoints (D‑16). Footprint pads are a *guess* from the dome size; `apply_to_kicad.py --place` locks them at the CAD positions (SW1 E, SW2 N, SW3 W, SW4 S). |
| J5 | Tag‑Connect TC2030‑NL pads | SWD, reset and SWO on the board bottom. Not fitted, not in the BOM. |

## Pin map (U1)

| Function | Pins | Note |
|---|---|---|
| Buttons N, E, S, W | P0.00–P0.03 | P0 is the low‑power domain; pins can wake from System OFF. |
| 32 kHz crystal | P1.00/XL1, P1.01/XL2 | Fixed. |
| Accelerometer I²C + interrupts | P1.11 SCL, P1.12 SDA, P1.13 INT1, P1.10 INT2 | TWIM on P1. INT2 moved from P1.14 (inner pad 36) for routing. |
| E‑paper SPI | P2.01 SCK, P2.02 MOSI, P2.05 CS, P2.09 DC | SCK, MOSI, CS on SPIM00's dedicated pins. DC is a GPIO (Zephyr's mipi‑dbi‑spi `dc-gpios`); it moved from P2.00 because inner pad 12 walled SCK's pad 17 in. |
| E‑paper control | P2.03 RST, P2.04 BUSY, P2.06 EPD_PWR_N | |
| Trace | P2.07 SWO | To J5. |

Unused pins are marked no‑connect. P1.02/P1.03 are the NFC pins.

## Switching loops (first measurement, 12/11)

`kicad-loop-check` on the autorouted board (commit a89349a), 10 MHz, pours meshed at 0.5 mm. Each number is the inductance of the board copper the switch sees, parts shorted pad to pad.

| Loop | L (nH) | R (mΩ) |
|---|---|---|
| EPD boost: Q2, D1, VGH cap C14 | 51.6 | 238 |
| EPD pump, VGL: Q2, C18, D3, VGL cap C15 | 39.3 | 201 |
| EPD pump, clamp: Q2, C18, D2 | 9.3 | 60 |
| Module supply: U1 VDD, C5 (100n) | 3.5 | 15 |
| Module supply: U1 VDD, C4 (4.7u) | 3.6 | 17 |

The module's decoupling is tight. The e‑paper booster is not: Q2, L2, D1–D3, C18 and R2 sit right of the FPC connector (x +13…+20 mm) and their reservoir caps C14, C15 and C17 left of it (x −10…−13 mm), so the boost and VGL loops run about 30 mm each way. A tight loop of these part sizes is 2 to 6 nH (*guess*, typical two‑layer layouts). Fix by placement, not routing: move the booster next to its caps (or the caps to the booster), then re‑measure and set `max_nH` limits in `tag-board.loops.toml` so CI holds them.

## Open items

- R2 (RESE): 3 Ω or 0.47 Ω, depending on which HAT setting the 1.54" panel uses.
- Crystal load capacitance vs the nRF54L15 internal caps.
- Routing is an autorouted first pass (12/11): it proves the board routes on two layers, not a finished layout. The booster needs re‑placing first (see *Switching loops*). Worth a hand pass in the GUI: the DCC/DECD loop to L1, the long top-side button runs across the panel area, and copper near the antenna end of U1.
- Crystal Y1 and its DNP load caps sit below U1; check against the AN54LV-15 layout guide before ordering.
