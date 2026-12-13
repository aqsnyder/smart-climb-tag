# Tag board v0.1: PCBWay order

> **Superseded, do not order.** J1 is mirrored to the panel (panel VCOM would land on J1 pin 1). Use [v0.2](../v0.2/PCBWAY-ORDER.md).

Manufacturing data for the tag board, built with kicad-fab-package from commit `822e10b` (12/11).
Checked against PCBWay's standard limits: DRC 0 violations / 0 unconnected / 0 schematic parity issues,
ERC 0 errors, `hw/fab.py check` ok (pcbway-standard).

**Upload:** `tag-board_v0.1_pcbway_gerbers.zip` (9 Gerbers + plated and non-plated drill files).

## Order settings (Aaron's choices, 12/11)

| Setting | Choice | Why |
|---|---|---|
| Thickness | **1.0 mm** (not the 1.6 mm default) | The shell stack-up and the Onshape model assume 1.0 mm |
| Surface finish | **ENIG** | The Raytac module is LGA with 0.5 mm pitch pads; HASL can leave them uneven |
| Size | 66 mm round (66.05 x 66.05 mm) | Inner cut-outs: FPC slot 13 x 1.4 mm, 3 screw holes, locating slot |
| Layers | 2 | |
| Vias | Tented | |
| Material | FR-4, standard Tg | |
| Copper | 1 oz outer | |
| Min track / space | 6 / 6 mil (0.15 mm) | No extra charge |
| Min hole | 0.2 mm (212 vias 0.2/0.5 mm, 3 at 0.3 mm, 3 non-plated 0.99 mm) | No extra charge |
| Solder mask | Both sides, any colour | |
| Silkscreen | White | |
| Castellated holes, edge connector | No | |
| Stencil | Optional, top + bottom | C6 and C7 are DNP but have apertures (harmless) |

## Folders

- `fab/`: Gerbers, drill files and drill maps, Gerber job file, ODB++
- `assembly/`: XYRS and KiCad position file, assembly drawings (top, bottom)
- `bom/`: BOM (CSV, per-designator CSV, MacroFab xlsx) and its checks
- `docs/`: schematic PDF, board STEP (from `hw/export`, all models), export manifest

The package's own STEP check fails because kicad-fab-package only adds a part library that is a git
submodule, and this repo keeps `hw/lib` in the tree. The STEP here is `hw/export/tag-board.step`.
