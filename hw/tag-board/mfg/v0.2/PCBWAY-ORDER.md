# Tag board v0.2: PCBWay order

Manufacturing data for the tag board, built with kicad-fab-package from commit `a8d273c` (12/12).
Checked against PCBWay's standard limits: DRC 0 violations / 0 unconnected / 0 schematic parity issues,
ERC 0 errors, `hw/fab.py check` ok (pcbway-standard). Loop inductance under the CI limits; heights clean;
Onshape V30 interference check clean.

**Upload:** `tag-board_v0.2_pcbway_gerbers.zip` (9 Gerbers + plated and non-plated drill files).

**What changed from v0.1 (not ordered):** J1 was mirrored to the panel. The tail folds back through the slot, so
J1 pin j now carries panel pin 25 − j (GDEY0154D67 datasheet p.6). The panel rail caps moved to J1's right end and
the board was re‑routed. R2 is 2.2 Ω (BOM only). See `hw/tag-board/README.md`.

## Order settings (Aaron's choices, 12/11 and 12/12)

| Setting | Choice | Why |
|---|---|---|
| Quantity | **10** | Same price as 5 on the 12/12 quote |
| Thickness | **1.0 mm** (not the 1.6 mm default) | The shell stack-up and the Onshape model assume 1.0 mm |
| Surface finish | **ENIG** (1U") | The Raytac module is LGA with 0.5 mm pitch pads; HASL can leave them uneven |
| Size | 66 mm round (66.05 x 66.05 mm) | Inner cut-outs: FPC slot 13 x 1.4 mm, 3 screw holes, locating slot |
| Layers | 2 | |
| Vias | Tented | |
| Material | FR-4, TG 130-140 | |
| Copper | 1 oz outer | |
| Min track / space | 6 / 6 mil (0.15 mm) | No extra charge |
| Min hole | 0.2 mm (216 at 0.2 mm, 6 at 0.3 mm, 3 non-plated 0.99 mm) | No extra charge |
| Solder mask | Green, both sides | |
| Silkscreen | White | |
| Castellated holes, edge connector | No | |
| Stencil | **None** (Aaron 12/12: hand paste) | C6 and C7 are DNP but have paste apertures (harmless) |
| Shipping | DHL | |

Quote 12/12 for these settings (v0.1 data, same board size and options): $49.32 for 10, 3–4 day build, DHL
$26.55 to the US, $74.39 total after the 3% member discount; customs and VAT not included.

## Folders

- `fab/`: Gerbers, drill files and drill maps, Gerber job file, ODB++
- `assembly/`: XYRS and KiCad position file, assembly drawings (top, bottom)
- `bom/`: BOM (CSV, per-designator CSV, MacroFab xlsx) and its checks
- `docs/`: schematic PDF, board STEP (from `hw/export`, all models), export manifest

The package's own STEP check fails because kicad-fab-package only adds a part library that is a git
submodule, and this repo keeps `hw/lib` in the tree. The STEP here is `hw/export/tag-board.step`. Its paste
check fails on C6 and C7 (DNP crystal caps with paste apertures); no stencil is ordered.
