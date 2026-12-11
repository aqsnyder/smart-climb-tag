# Onshape model

**V22 `28816cc6ef3b7cf94bba526f` (12/11, latest):** back shell only. The battery door bore now runs up to the 45° groove roof. Before, a 0.15 mm ring was left floating between the bore top and the roof (V19 + V20; Aaron spotted it). Fit unchanged: door, cell, contacts and shells interference-free.

**V21 `582e0068dca3b21ea359fc26` (12/11):** chalk-proof buttons (Aaron 12/11). Each TPU cap has a 0.6 mm wiper band just under its top, Ø8.0 line-to-line with the shell hole (the stem stays Ø7.6), with a 45° lead to the top so it still prints top-down without support. Cap top fillet 0.3 (was 0.5); the shell's button-hole lead-in fillet is 0.5 (was 1.0) so the band stays in the straight bore over the 0.35 mm press travel. Dome centres, board outline and keep-outs unchanged. Built on V20.

**V20 `12d6988d7faf0123fae687ad` (12/10):** battery contacts (Aaron picked the Keystone 122 + 112 CR2450 pair, catalog p.38). The 112 negative spring is 1.0 mm tall free and the cell sat 1.0 mm under the PCB, so it had no preload: the door is now 2.4 mm thick (was 2.0) and the cell sits 0.6 mm under the board (0.4 mm preload, *guess* at the right working height). The lug groove and lip move up with it (DOOR_LIP 1.6), so the bayonet works as before and the coin slot floor is 1.2 mm. The 122 positive finger stands 5.4 mm below the board at 135°, so the back shell has a pocket for it (r 12.25–14.6, ±9.5°, vertical walls, open upward). Both contacts are in the assembly with part info; no interference (trimesh check on the workspace). Changed parts: back shell and door. Renders unchanged (internal faces only).

**V19 `af067565c573859f5eb27e27` (12/10):** back shell only. The roof over the battery door bore and the lug grooves is now a 45° cone from the groove's outer edge (r 14.2) up to the cell pocket (r 12.55), instead of a flat 1.65 mm ledge that printed as a bridge and strung (Aaron's print). Nothing bears on it: the cell's spring loads the lugs against the lip. Renders unchanged (internal face).

**V18 `90b6fd7911ca8c35f01effd2` (12/10):** shell clocking key (Aaron: the halves only lined up with the screws by guesswork). One 4 mm tab inside the front-shell rim at +y ("up", same side as the base's up notch) drops into a matching notch in the back-shell lip (0.3 mm clearance each side), so the shells seat one way only, with the screw holes lined up. The tab fills the lip gap for the lip's 0.8 mm, then has a 45° underside up to the wall so it prints face down without support and clears the PCB edge by 0.2 mm. A 1.2 × 0.4 mm tick on the outside of both shells at +y lets you line them up by eye first. Rotated wrong, the lip sits on the tab and leaves a 0.8 mm gap. ECAD: new bottom keep-out sector at the key.

**V17 `7634a419c29fa3ca0db74baf` (12/10):** battery door from Aaron's print. Coin slot 1.9 wide × 1.2 deep (was 1.4 × 0.6; the cell sits on the door's inner face, so the door can't grow inward, and the slot leaves a 0.8 mm floor). Lug groove axial play 0.3 mm (was 0.15, which needed scraping), entry notches 2° wider each side, detent ridge r 0.45 so the click survives the extra play.

**V16 `798770016edf58db974b6f9b` (12/10): twist‑lock bezel** after the V15 snap failed on the print. A stiff 2 mm ring sits outside the front shell's top edge; 3 lugs (`BZ_LOCK`, 25°) go down entry slots and turn 30° clockwise into L‑grooves (flat top, 45° floor) past a detent bump (0.45 mm on the groove root) to a stop. The V14/V15 cone, ledge, face lip and snap tabs are gone; the shell's top outer edge has a 0.6 mm 45° chamfer under the ring flange. Checked by boolean intersection: locked and entry positions are clear, lift‑off at the entry angle is clear, mid‑turn hits only the detent bump, and turning the wrong way is blocked. (An earlier "V16" `749d71abffe892156665f311` locked counter‑clockwise; ignore it.)

**V15 `9d59ce75b0e971c1b4934574` (12/10):** flush bezel joint (Aaron's pick): the front-shell cone stops 1 mm in from the side wall, leaving a 1 mm ledge the ring's flat bottom sits on, flush with the wall (`BZ_LEDGE`). Pry notch (5 mm × 0.8 mm) in the ring's bottom edge under the 45° tab.

**V14 `9dfb54c6e178e38fd91a9160` (12/10): v2 print feedback.** Battery door is a quarter‑turn bayonet (2 lugs, 90° turn, rounded detent ridge, coin slot; no O‑ring). Bezel ring sits on a 45° cone on the front shell and hooks 4 snap tabs under a 0.3 mm face lip with a 0.5 mm undercut, so the front shell prints face down with no supports; the shell's inner wall follows the cone above the PCB. Up‑mark notch across the base lip. New .fs helpers: `sector()` (sketch + extrude annular sector) and `bezelGeom()`. `export_stl.py` now flips the door (lugs on the plate).

**V13 `4c583fb4d69c3aa4109c9361` (12/10): printability fixes from Aaron's first test print.** 1.2 mm minimum feature (`MIN_FEAT`). E‑paper corner ribs 1.2 mm wide, and their x‑legs stop at the lens pocket edge so nothing floats over the pocket in the print orientation. PCB locating pins Ø2 (board holes Ø2.2, collars r 2.0). Screw posts and bosses r 2.5 (1.3 mm wall). Detent bumps are Ø4 × 0.8 rounded frustums with R0.5 crowns, dimples are 45° cones. Back‑shell alignment lip: inner 1.2 mm of the wall (thickened inward) stands 0.8 mm proud and fits inside the front wall with 0.15 mm clearance. Battery‑door ring wall 1.2 mm.

**V12 `8da0325e68dabc0a496ce1a9` (12/09):** PCB sandwich clamp at each screw: front‑shell boss now stops on the PCB top and a back‑shell post (r 2.3) holds it from below, so the board only needs Ø2.5 M2 clearance holes (3.25 mm of board outside them, was 1.9). Screw head seat 0.3 mm below the back face, pilot hole ends 0.6 mm under the front face (about 2.8 mm of thread in the boss, *guess* good enough; pull test). Push with `mechanical/onshape/push_fs.py`.

**V11 `ccd8ee39dcae8782b104f5bb` (12/09):** 3 shell screws (45/165/285°, r 28.5) instead of 4, bosses r 2.3, full PCB holes (1.9 mm web to the edge); PCB clamped by 3 front pads + 3 back posts (r 30 at 105/225/345°) and located by a pin in a round hole (135°) and one in a slot (315°); cap flange r 5.0; detents moved in to r 22.5; wall screw modelled with threads, point and Phillips recess.

**V10 `454ca7e744bd23c7a07ef06c` (12/09):** e‑paper mounting: 4 L locating ribs under the front‑shell ceiling (0.15 mm clearance), PORON foam pad (0.6 mm compressed) on the PCB, 13 × 1.4 mm FPC slot in the PCB, FPC tail and a 24p connector envelope on the PCB back.

**V9 `fb19f1b4ffabebbecff54794` (12/09):** no thumb notch in the base lip (Aaron).

**V8 `6907bb7d961537796c0fa1d6` (12/09):** base discs are steel (Aaron); magnets only if the pull test is weak.

**V7 `e375961b6b74a756b1d5f1a2` (12/09):** low‑profile buttons: flat cap top 0.3 mm below the shell face, R1 lead‑in on the holes (Aaron). Lens 33.8 mm square with R1.5 corners in a 34 mm R1.6 pocket, 1.65 mm glue land around the 30.5 mm window, 0.15 mm gap for a 3M 468MP adhesive frame.

**V6 `7923da80a36a62a73b961f1f` (12/09):** rounded edges (Aaron): base lip R1.5 outside / R0.7 inside, bezel crown R1.2, screen window corners R2 with an R0.8 top edge, button holes R0.5, tag back edge R1. Fillets use `filletAt()` in the .fs, which picks edges by a point on them.

**V5 `efc4e184106b0a5fa22acfcc` (12/09):** magnet pitch radius 19 → 20.5 mm (default and instance). The wall from the magnet pockets to the battery‑door recess was 0.3 mm; now 1.8 mm.

To push .fs changes, run `python3 mechanical/onshape/push_fs.py ["version name" "description"]`, which does this: POST the file to `featurestudios/d/{did}/w/{wid}/e/5960096f23379a80f13d9672`, read the new namespace from `.../featurespecs`, then update the Part Studio feature (and its enum parameter) to that namespace.

**Status (12/08):** built. The Feature Studio "SCT features" in Aaron's document holds [`onshape/sct_features.fs`](onshape/sct_features.fs). Part Studio 1 has one feature, "Smart Climb Tag parts", that builds all the printable parts (plus the HW reference parts in Assembled layout; V3 `ee72ca1edacbaa926e52e2d1` is the latest version). Its dialog has: layout (Print / Assembled), tag diameter, base diameter, magnet diameter / thickness / pitch radius, and press-fit clearance. Bounding boxes match the CadQuery STLs. To change the code, edit the .fs here, paste it into the Feature Studio, then update the feature to the new version.

## Original handoff

Goal: rebuild the printable parts from `tag_parts.py` as a **parametric Part Studio** in Aaron's Onshape document, so he can edit it with a feature tree.

- Document: https://cad.onshape.com/documents/d04091a63351f1b3ff3ee3be/w/544c42834ff5139bca040221/e/15bdec0e9a38072be9418483 (did `d04091a63351f1b3ff3ee3be`, wid `544c42834ff5139bca040221`, eid `15bdec0e9a38072be9418483`)
- Auth: the cloud environment has a Network secret that adds `Authorization: Basic …` to every request to `cad.onshape.com`. Don't add your own auth header. First check: `GET /api/v10/documents/{did}` should return 200.
- Approach:
  1. Create Part Studio variables (`#TAG_D`, `#BACK_H`, `#MAG_D` …) that mirror the parameters at the top of `tag_parts.py`.
  2. Build each part with sketches + extrudes/revolves via `POST /api/v10/partstudios/d/{did}/w/{wid}/e/{eid}/features`, one feature at a time, checking each response for errors before the next.
  3. Order: base → back shell → battery door → front shell → bezel ring → button cap → start chips. One Part Studio per part keeps the trees short.
  4. If feature-by-feature gets too costly, fall back to importing `step/*.step` with `POST /api/v10/blobelements/d/{did}/w/{wid}` (translate on), then build variables later.
- Done when: every part in Onshape matches the STL bounding boxes printed by `tag_parts.py`, and changing `#TAG_D` updates the shells.

## After every version

Re‑export the STLs (below), the ECAD interface (`python3 mechanical/ecad/export_interface.py <vid>`, see [`ecad/README.md`](ecad/README.md)) and the renders (`renders/fetch_cad.py` + `renders/render_cad.py`), all in one commit.

## Exporting STLs

The `/parts/.../stl` export redirects to `cad-usw2.onshape.com`, which this environment's network does not allow, so curl silently left the old files in place (the V2 "export" never replaced the CadQuery STLs). Run [`onshape/export_stl.py`](onshape/export_stl.py) `<version id>`: it does all of the below. It uses the tessellation endpoint on `cad.onshape.com` instead and convert with [`onshape/tess2stl.py`](onshape/tess2stl.py):

```
GET /api/v10/partstudios/d/{did}/v/{vid}/e/{eid}/tessellatedfaces?partId={pid}&chordTolerance=0.02&angleTolerance=0.04363
python3 onshape/tess2stl.py part.json stl/part.stl
```

Then centre each mesh, set min z to 0, and flip the front shell and button cap 180° about X so they sit in print orientation. Check every edge is shared by exactly two triangles.
