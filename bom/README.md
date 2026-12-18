# BOM cost tracking

**These are example parts used to price each function, not a chosen BOM.** Nothing here binds the schematic or layout. A board-layout session should pick parts on engineering merit (Q-11 display, Q-18 module are still open) and then update these files to match, not the other way round.

| File | What it holds |
|---|---|
| `parts.csv` | One row per electrical/bought function per tag: example part, alternatives, pilot price (~25–30 pcs) and production price (1k+), each marked `quoted` (with source URL and date) or `guess` |
| `fixed_costs.csv` | Per-batch costs (PCBs, stencil, shipping, spares) and one-time production costs (tooling, certification) |
| `prod_extras.csv` | Per-tag production costs that are not parts: bare PCB, assembly, moulded plastics |
| `bom_cost.py` | Rolls the CSVs up into totals. `python3 bom/bom_cost.py --pilot-tags 25 --set 100` |

## Updating

1. Change a price: edit the row, set `*_basis` to `quoted`, add the URL and the date you checked it.
2. Swap a part: change `example_part` and move the old one into `alternatives`. Add a row for a new function; delete rows for functions the design drops.
3. Rerun `bom_cost.py` and paste the output into `docs/cost.md`.

Scope of the pilot numbers: Aaron orders bare boards from PCBWay, reflows himself, and prints shells, caps and bases from filament he already owns, so the pilot counts only boards, components, magnets and cells.

Order lists: [`prototype-order.md`](prototype-order.md) (mechanical parts and boards bought so far) and [`tag-board-v0.2-order.md`](tag-board-v0.2-order.md) (DigiKey parts to populate the 10 v0.2 boards).
