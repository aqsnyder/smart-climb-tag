# Printable prototype parts

**Source of truth: the Onshape model** ([document](https://cad.onshape.com/documents/d04091a63351f1b3ff3ee3be/w/544c42834ff5139bca040221/e/15bdec0e9a38072be9418483)), built by one custom feature from [`onshape/sct_features.fs`](onshape/sct_features.fs). The STLs in [`stl/`](stl/) are exported from Onshape version **V33** (`d95226d9992915777b6c3aab`; geometry from V32 back-shell pocket clearance). Get STEP files straight from Onshape (right-click a part → Export).

Every change goes in as a new Onshape version, and the STLs here are re-exported from that version. The version history in Onshape is the change log for the geometry. [`tag_parts.py`](tag_parts.py) is the earlier CadQuery version, kept for reference only.

Materials are set in Onshape: PETG for the base, shells and door; PLA for the start chips (print the bezel ring in PETG; it is tougher than PLA); TPU 95A for the button caps; clear polycarbonate for the lens. The lens is 33.8 × 33.8 × 0.8 mm, cut from sheet rather than printed, so it has no STL.

All dimensions are first guesses. **Print one set and check the fits before printing more.**

| Part | Qty per tag | Material | Orientation | Notes |
|---|---|---|---|---|
| `base.stl` | 1 per wall spot | PETG / ASA | Flat side down | 1 countersunk #10 / 5 mm wood screw. Pockets take 4 magnets or 4 steel discs |
| `tag_back_shell.stl` | 1 | PETG / ASA | Back face down | 4 magnet pockets open to the back; glue the magnets in |
| `tag_front_shell.stl` | 1 | PETG / ASA | Face down | No supports (V14) |
| `bezel_ring.stl` | 1 | PETG in route colour | Bottom down | Twist‑lock (V16): drop on with the 3 lugs in the shell slots, turn 30° clockwise until it clicks. Turn back to remove. Print one per hold colour |
| `battery_door.stl` | 1 | PETG | Inner face (lugs) down | Quarter‑turn bayonet: lugs into the notches, push, turn 90° with a coin until it clicks |
| `button_cap_tpu.stl` | 4 | TPU 95A, dark | Dome tip down, plunger up | The plunger is sized to stop 0.1 mm above a 5 mm snap dome on a PCB whose top face is 2.5 mm above the shell joint |
| `button_mark_tpu.stl` | 4 | TPU 95A, contrast colour (white/orange) | Same coordinates as the cap | Inlay dot in the cap tip. Load it with the cap as one object (see below) |
| `start_chip_S.stl` / `start_chip_TOP.stl` | as needed | PLA / PETG in route colour | Flat | Small countersunk wood screw. Swap filament at the letter height for two colours |

## Multicolour button caps (Bambu)

`button_cap_tpu.stl` and `button_mark_tpu.stl` share the same coordinates. In Bambu Studio, select both files and import them together, then answer **Yes** to "load as a single object with multiple parts". Give the cap your dark TPU and the mark a contrast colour. The mark sits at the bed, so the colour change happens only in the first 0.6 mm (3 layers at 0.2 mm). This needs an AMS that can feed TPU, or print the marks in PETG/PLA instead, which still bonds fine for a flush inlay. The caps carry a plain dot, not ▼ ✓ ▲, because the button roles change when the tag is mounted at a different rotation (D‑13, D‑16). The screen shows the symbol next to each button.

## Bought hardware for one tag + base

Each bought part is also in the Onshape model (Assembled layout, "HW" parts) with its part number, vendor and link in the part properties.

| Qty | Part | Part number / source | Notes |
|---|---|---|---|
| 4 | Tag magnets | [K&J D62‑N52](https://www.kjmagnetics.com/d62-n52-neodymium-disc-magnet), 3/8 × 1/8 in (9.525 × 3.175 mm) N52 | Snug press, plus a drop of superglue or epoxy |
| 8 | Base steel discs | [Amazing Magnets ZNSD063C](https://amazingmagnets.com/ZNSD063C-Zinc-plated-steel-disc), 3/8 × 1/16 in zinc‑plated steel, two stacked per pocket. Fallback if the pull test is weak: the same magnet, polarity **attracting** the tag's | Press in flush |
| 1 | Wood screw | #10 × 1‑1/4 in flat head (82°), any hardware store | Base to wall |
| 3 | Shell screws | Black‑oxide M2 × 10 thread‑forming screws for plastic, pan head, from [McMaster PT‑style screws](https://www.mcmaster.com/pt-style-screws) | Join the shells from the back, at 120° |
| 4 | Snap domes | [Snaptron GX05300](https://www.digikey.com/en/products/detail/snaptron/GX05300/20376493) (5 mm, 4‑leg), *guess* at the force: check the datasheet | Button click. Low‑profile SMD tact switches as a fallback |
| 1 | Coin cell | CR2450 (Panasonic, Renata, Energizer) | |
| 1 | Lens | 0.030 in (0.76 mm) clear polycarbonate sheet, [McMaster](https://www.mcmaster.com/products/polycarbonate-sheets/), cut to 33.8 × 33.8 mm with R1.5 corners | Stick to the shell with a 3M 468MP adhesive frame (0.13 mm) |
| 1 | E‑paper (candidate, Q‑11 open) | [Waveshare 1.54" raw panel](https://www.waveshare.com/1.54inch-e-paper.htm), 200 × 200, SSD1681 | |
| 1 | Foam pad | 1.0 mm PORON (e.g. 4701‑30), 26 × 30 mm, *guess* | Presses the e‑paper up to the lens |
| – | Glue | Superglue or 2‑part epoxy for the magnets | |

## Fit checks for the first print

1. Magnets and disc stacks are a snug press into their pockets (base Ø9.625, back shell Ø9.725) and sit about 0.1 mm below the face; glue them anyway. Too tight or too loose: change *Base pocket clearance* or *Back-shell pocket clearance* in the feature dialog (on diameter; 0.1 and 0.2 since V32, from Aaron's v14 print). Point the same pole outward on all four tag magnets.
2. The tag drops into the base lip at all 4 rotations and the detents click.
3. Pull‑off force feels right (target ≥ 30 N, which is about a 3 kg pull). Too strong: use steel discs in the base. Too weak: use magnets in both.
4. The lens sits flush in its pocket, and the 1.54" e‑paper active area is centred in the window.
5. Button caps move freely and click the domes on your PCB or perfboard. (V34) The stem has a small even gap in the hole and doesn't drag; at rest the cap's cone flange sits up against the inside of the hole, so no gap shows from the front.
6. The bezel ring drops on, twists 30° to a click and a stop, doesn't rattle, and twists back off.
7. (V13) The back-shell lip slides into the front shell by hand and the halves sit centred with no rock before the screws go in. (V18) Line up the outside ticks: the key tab drops into the lip notch, the screw holes line up, and turned any other way the halves stand 0.8 mm apart.
8. (V14) The battery door drops in, turns 90° with a coin, clicks shut, and survives 50 open/close cycles without the lugs or the ridge wearing smooth.

The Onshape model's Assembled layout also shows the hardware as grey "HW" parts (magnets, screws, CR2450, PCB envelope, snap domes and an e‑paper envelope), so you can check clearances. An interference check in V3 finds only the M2 screws in their pilot holes, which is intended.

## Differences from the concept renders

- **Battery door:** a two‑lug quarter‑turn bayonet (V14), not a threaded twist lock.
- **No anti‑rotation spurs** on the base back, since they would need supports. Add double‑sided tape or a second screw if the base spins.
