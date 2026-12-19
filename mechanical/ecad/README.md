# MCAD ↔ ECAD interface

The board's shape and everything around it come from the Onshape model. This folder is the handoff to KiCad, and it is **generated, never edited by hand**.

| File | What it is |
|---|---|
| `board_outline.dxf` | Edge.Cuts: Ø66 mm outline, 3 shell‑screw clearance holes, locating pin hole + slot, FPC slot. mm, tag centre at 0,0, front view |
| `board_interface.json` | Everything the board must respect: holes, clamp pads/posts (bare board), pins, button/dome centres, display + FPC + connector, foam pad, coin cell, top and bottom height keep‑outs. Tagged with the Onshape version |
| `board_interface.png` | Picture of the same data |
| `export_interface.py` | Makes the three files above from an Onshape version |

Current source: Onshape **V26** `12bbf3adc82a62a484659121` (see `board_interface.json`; V26 added a foam pad under the cell and thinned the battery door, with the cell and contacts where they were; V21, V22 and V34 changed only the button caps, the shell hole lead-in and the door bore, no board change; V34 shrinks the cap keep-out circles to r 4.65). V20 added `battery_contacts` (Keystone 112 on the cell centre, 122 at 135°) and cut the gap over the cell to 0.6 mm. V14 added a top‑side height limit at the board edge, under the front shell's 45° inner wall (0.45 mm at the edge). V18 added a bottom keep-out sector at +y for the shell clocking key.

## Who owns what

| Item | Owner | Change it by |
|---|---|---|
| Board outline, holes, slots, pin positions, dome centres, connector and coin‑cell positions, height limits | MCAD (Onshape) | New Onshape version → re‑run `export_interface.py` → commit |
| Component choice, placement inside the limits, routing, copper keep‑outs | ECAD (KiCad) | KiCad, then the return path below |
| Anything ECAD needs that breaks a limit (taller part, moved connector) | Both | Write it in `docs/open-questions.md` or a PR comment; MCAD makes a new version first, ECAD follows |

The module is chosen (D‑18, Raytac AN54LV‑15). The display part stays open (Q‑11): the connector, foam and FPC here are envelopes, not parts.

## MCAD → ECAD

1. Change the CAD in Onshape and save a version (see [`../ONSHAPE.md`](../ONSHAPE.md)).
2. `python3 mechanical/ecad/export_interface.py <version id>` and commit the outputs in the same commit as the STLs.
3. In KiCad: run `apply_to_kicad.py hw/tag-board/tag-board.kicad_pcb` in KiCad's Python (close the board first). It puts `board_outline.dxf` on Edge.Cuts, sets the thickness, adds rule areas for the clamp pads, bosses, posts, foam pad and shell key, outlines every height limit on User.1 (top) and User.2 (bottom), puts the grid and drill origin at the tag centre, and writes the Onshape version on User.Comments. It replaces only what it drew before. With `--place` it also moves and locks SW1–SW4 (domes E, N, W, S) and J1 (FPC connector, bottom). A KiCad session should check that the version on User.Comments matches `board_interface.json` before it routes anything. KiCad DRC can't check heights: the STEP check below does.

## ECAD → MCAD (return path)

1. Export the board from KiCad with its 3D models: `kicad-cli pcb export step --subst-models --grid-origin -o hw/export/tag-board.step hw/tag-board/tag-board.kicad_pcb` (the grid origin is the tag centre).
2. Import the STEP into the Onshape document (blob element, translated into its own Part Studio). Place it with its bottom face at `board.z_bottom` from the JSON, in the same frame (tag centre, front view).
3. Interference check: every component must sit inside the JSON height limits and clear the shells, pads, posts, pins, foam and caps. Run it in an Onshape Assembly (or by script once a board exists), and record the result and both version ids in the PR.
4. If the check fails, either move the part in KiCad, or make a new Onshape version that makes room and re‑run step MCAD → ECAD.

*Guess:* the script for steps 2 and 3 gets written with the first real board; until then, a session does them by hand through the API.

## Open items found while generating this

- The CR2450 sits on the battery door with its top 1.0 mm below the PCB. Decided 12/09: spring contacts on the PCB bottom bridge the gap (centre spring on the negative face, side finger on the can), no SMD holder. Parts not chosen yet.
- The FPC exit side and length are guesses until the panel is chosen (Q‑11).
