# CLAUDE.md: handoff for coding sessions

This repo plans a **smart bouldering route tag**: an e‑paper + BLE puck that shows the setter's grade and the community's vote, mounted on a screwed‑in base. Right now it holds **planning docs only**. Read this file, then the docs listed below, before writing code.

## Who and why

- Owner: Aaron (GitHub `aqsnyder`). Hardware engineer: comfortable with KiCad, BLE, nRF boards, Zephyr. Engineering depth is welcome; don't over‑explain basics.
- Target user: route setters at Aaron's climbing gym. Setter UX beats feature count.
- Aaron's Claude usage can be tight. Prefer focused, incremental work with clear stopping points over long exploratory loops.

## Read first

| File | What it gives you |
|---|---|
| `docs/requirements.md` | Numbered requirements (F‑, P‑, E‑, C‑, S‑). Cite IDs in commits and tests. |
| `docs/decisions.md` | Proposed decisions D‑1…D‑12. Don't silently contradict one; add a superseding entry. |
| `docs/ble-protocol.md` | Advert payload, GATT table, state machine, security model. This is the firmware/app contract. |
| `mechanical/ecad/` | Generated MCAD→ECAD handoff: board outline DXF + interface JSON from the Onshape version. Read before any KiCad work. |
| `docs/power.md` | Part candidates, power budget, PCB notes for KiCad. |
| `docs/mechanical.md` | Base + tag mechanics, stack‑up, robustness tests. |
| `docs/tag-ui.md`, `docs/app-ux.md` | Screen states and app flows, with SVG mockups in `docs/assets/img/`. |
| `bom/` | Cost tracking: example parts per function with dated prices. Placeholders, not a part selection. |
| `docs/roadmap.md` | Phased task list with "done when" criteria. **Start here for what to do next.** |
| `docs/open-questions.md` | Unknowns. If a task depends on one, ask Aaron or make the most reversible choice and note it. |

## Conventions

- Commit as Aaron so he shows up as the contributor: `git -c user.name="Aaron Snyder" -c user.email="98185673+aqsnyder@users.noreply.github.com" commit …`, with Claude as a `Co-Authored-By:` trailer. Never put his personal email in the repo.

- Anything that is an estimate or guess is marked with a `{: .guess }` callout or the word *guess*. Keep doing that. Replace guesses with measured/quoted values and cite the source.
- Docs are Jekyll + just‑the‑docs, served by GitHub Pages from `/docs` on `main`. Every page needs front matter with `title` and `nav_order`. Diagrams: Mermaid code blocks or SVG files in `docs/assets/img/`. Use relative links like `power.html`.
- Planned code layout (create as needed):
  - `firmware/`: nRF Connect SDK (Zephyr) application, MCUboot, ztest unit tests on `native_sim`.
  - `app/`: Flutter setter app (`universal_ble`, D‑20). `app/README.md` has the layout and the bring‑up test. `flutter test` needs no hardware; the APK is built by `.github/workflows/app.yml` because cloud sessions can't download the Android SDK.
  - `tools/`: Python scripts (`bleak`) for talking to a tag from a laptop; shared HMAC test vectors.
  - `mechanical/`: CadQuery scripts → STEP/STL.
  - `hw/`: KiCad 10 boards, laid out by [kicad-project-template](https://github.com/aqsnyder/kicad-project-template) (`hw/tag-board/` is the tag PCB, `hw/lib/` the part library). See *ECAD tools* below.
  - `renders/`: Blender (`bpy`) concept model + render script; output in `docs/assets/renders/`. Update it when D‑13 geometry changes, or replace it with renders from the real CAD.
- Protocol changes: update `docs/ble-protocol.md` in the same commit as the firmware or app change, and bump the protocol version byte.

## Suggested first session (pick one track)

1. **Firmware track** (Roadmap 1A): a first version is written, not yet run on a board. `firmware/README.md` has the build, flash and bring‑up steps and the guesses to replace with measurements. Cloud sessions: the toolchain is in the `zephyrprojectrtos/ci:v0.29.2` image on Docker Hub (ghcr.io and Nordic's sites are blocked).
2. **Protocol track**: write `tools/tagproto.py` that encodes/decodes the advert and signed GATT writes, plus test vectors in `tools/vectors.json`. Both firmware and app test against these.
3. **Mechanical track** (Roadmap 1C): CadQuery base + tag shell with bayonet and magnet pockets, parameterised.
4. **Hardware track** (Roadmap 2): module is chosen (D‑18, Raytac AN54LV‑15). Board project is `hw/tag-board/`; read *ECAD tools* first.

## BOM and cost files are placeholders

`bom/` and `docs/cost.md` price each function with an **example part** so we can track rough cost. They are not a part selection. When you do schematic or layout, choose parts on engineering merit (and check Q‑11/Q‑18 with Aaron), then update `bom/parts.csv` to match what you chose. Don't pick a part just because it is in the BOM file.

## CAD, renders and the board stay in step

Onshape is the source of truth for mechanics (`mechanical/ONSHAPE.md`). After every new Onshape version, in the same commit:
1. `python3 mechanical/onshape/export_stl.py <vid>` (printable STLs)
2. `python3 mechanical/ecad/export_interface.py <vid>` (board outline DXF + interface JSON for KiCad; see `mechanical/ecad/README.md`)
3. `python3 renders/fetch_cad.py <vid> /tmp/cad` then `renders/render_cad.py` (every site image comes from the CAD)

A KiCad change goes back the other way: export a STEP, check it against the shells in Onshape, and record both version ids (`mechanical/ecad/README.md`).

## ECAD tools (KiCad sessions)

Use Aaron's own KiCad 10 tools for every board. Each repo's README is the manual; don't reinvent what they do.

| Tool | Use it for |
|---|---|
| [kicad-project-template](https://github.com/aqsnyder/kicad-project-template) | Already applied (`init-repo`, `new-board hw/tag-board`). Gives the title block, front pages (`hw/tools/frontpages.py`), fab switching and checks (`hw/fab.py`), net classes, the `hardware` CI workflow, and `hw/tools/schdraw.py` for drawing schematic sheets from a script. Don't edit the copied files in `hw/` (`hw/tools/check_copies.py` fails); change the template and run `update-repo`. |
| [kicad-part-importer](https://github.com/aqsnyder/kicad-part-importer) | Every non‑stock part: import the vendor zip (Ultra Librarian, SamacSys, SnapEDA) into `hw/lib` with `--link-3d`, then `kicad-part-importer --check-3d`. Every part needs a 3D model, because the board STEP goes back to Onshape for the interference check. Stock KiCad symbols are fine for passives and generic parts. |
| [kicad-assembly-kit](https://github.com/aqsnyder/kicad-assembly-kit) | Assembly drawings, pick list and order sheet for the hand‑built prototypes. |
| [kicad-loop-inductance](https://github.com/aqsnyder/kicad-loop-inductance) | Loop inductance of each board's switching loops, solved from the copper with FastHenry. Loops and limits live in `hw/<board>/<board>.loops.toml`; CI (`.github/workflows/loops.yml`) fails when one is open or over its limit. Run it after any placement or routing change near a converter, and add a loop for every new switcher. |
| [kicad-fab-package](https://github.com/aqsnyder/kicad-fab-package) | The fab package at a git commit (Gerbers, drills, BOM, STEP, manifest). Runs in CI on `hw-v*` tags. |

- Pinned versions: `pip install -r hw/requirements-tools.txt`.
- MCAD→ECAD on this board: `mechanical/ecad/apply_to_kicad.py` (outline, holes, rule areas, height map, origin; `--place` locks the domes and FPC connector at the interface positions). Run it in KiCad's Python after every new interface file.
- In a cloud session KiCad isn't installed and the KiCad PPA is blocked. Use the official image instead: `sudo dockerd &`, `docker pull kicad/kicad:10.0-full`, then run `kicad-cli` and Python scripts that need `pcbnew` through `docker run --rm -u 0 -v $PWD:$PWD -w $PWD kicad/kicad:10.0-full …`.
- Vendor CAD zips need a login, so Aaron downloads them into `Downloads\sct-parts\` on his PC and the session stages them from there.

## Things to check with Aaron before doing

- Choosing a specific display part (Q‑11), or changing the module (D‑18).
- Anything that costs money (ordering boards/parts) or publishes (repo visibility, app store).
- Changing a Proposed decision.
