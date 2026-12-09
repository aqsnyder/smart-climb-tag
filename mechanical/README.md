# Printable prototype parts

**Source of truth: the Onshape model** ([document](https://cad.onshape.com/documents/d04091a63351f1b3ff3ee3be/w/544c42834ff5139bca040221/e/15bdec0e9a38072be9418483)), built by one custom feature from [`onshape/sct_features.fs`](onshape/sct_features.fs). The STLs in [`stl/`](stl/) are exported from Onshape version **V3 hardware, bezel snap, button domes** (`ee72ca1edacbaa926e52e2d1`). Get STEP files straight from Onshape (right-click a part → Export).

Every change goes in as a new Onshape version, and the STLs here are re-exported from that version. The version history in Onshape is the change log for the geometry. [`tag_parts.py`](tag_parts.py) is the earlier CadQuery version, kept for reference only.

Materials are set in Onshape: PETG for the base, shells and door; PLA for the start chips (print the bezel ring in PETG so the snap bead flexes); TPU 95A for the button caps; clear polycarbonate for the lens. The lens is 32.8 × 32.8 × 0.8 mm, cut from sheet rather than printed, so it has no STL.

All dimensions are first guesses. **Print one set and check the fits before printing more.**

| Part | Qty per tag | Material | Orientation | Notes |
|---|---|---|---|---|
| `base.stl` | 1 per wall spot | PETG / ASA | Flat side down | 1 countersunk #10 / 5 mm wood screw. Pockets take 4 magnets or 4 steel discs |
| `tag_back_shell.stl` | 1 | PETG / ASA | Back face down | 4 magnet pockets open to the back; glue the magnets in |
| `tag_front_shell.stl` | 1 | PETG / ASA | Face down | Supports needed only under the bezel step ledge (touching build plate) |
| `bezel_ring.stl` | 1 | PETG in route colour | Flat | Snaps onto the front shell step (0.3 mm bead into a groove). Print one per hold colour |
| `battery_door.stl` | 1 | PETG | Flat | Press fit, coin slot to pry out |
| `button_cap_tpu.stl` | 4 | TPU 95A | Dome tip down, plunger up | The plunger is sized to stop 0.1 mm above a 5 mm snap dome on a PCB whose top face is 2.5 mm above the shell joint |
| `start_chip_S.stl` / `start_chip_TOP.stl` | as needed | PLA / PETG in route colour | Flat | Small countersunk wood screw. Swap filament at the letter height for two colours |

## Hardware for one tag + base

- 4 × Ø10 × 3 mm N52 disc magnets in the tag. In the base, either 4 more magnets (strongest; put them in with the polarity that **attracts** the tag's) or 4 × Ø10 × 3 mm steel discs
- 1 × CR2450
- 4 × M2 × 10 self‑tapping screws (join the shells from the back, at 45°)
- 4 × 5 mm metal snap domes (button click), or 4 low‑profile SMD tact switches
- 1 × 32.8 × 32.8 × 0.8 mm clear PC or acrylic sheet (lens)
- 1 × #10 / 5 mm countersunk wood screw (base to wall)
- Superglue or 2‑part epoxy for the magnets

## Fit checks for the first print

1. Magnets press into their pockets (adjust `FIT`, default 0.2 mm).
2. The tag drops into the base lip at all 4 rotations and the detents click.
3. Pull‑off force feels right (target ≥ 30 N, which is about a 3 kg pull). Too strong: use steel discs in the base. Too weak: use magnets in both.
4. The lens sits flush in its pocket, and the 1.54" e‑paper active area is centred in the window.
5. Button caps move freely and click the domes on your PCB or perfboard.
6. The bezel ring snaps on, stays on when shaken, and pries off with a fingernail.

The Onshape model's Assembled layout also shows the hardware as grey "HW" parts (magnets, screws, CR2450, PCB envelope, snap domes and an e‑paper envelope), so you can check clearances. An interference check in V3 finds only the M2 screws in their pilot holes, which is intended.

## Differences from the concept renders

- **Buttons:** at the middle of each screen edge (D‑16). The renders and mockups still show them at the corners.

- **Magnets:** 4 disc magnets instead of one ring magnet, because a ring magnet big enough to clear a CR2450 is hard to buy. Four magnets at 90° still work at any of the 4 rotations (D‑13).
- **Battery door:** a press fit instead of a twist lock.
- **No anti‑rotation spurs** on the base back, since they would need supports. Add double‑sided tape or a second screw if the base spins.
