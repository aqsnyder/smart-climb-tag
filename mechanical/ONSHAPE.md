# Onshape model

## Button cap clearance and cone flange (V34 `cfdcb610e1c9369f6a1f464e`, 12/18, latest)

Aaron's v14 caps (V31, the V21 design) bound in the front shell, and the flat flange printed badly top-down. Two causes in the model: the Ø8.0 wiper band was line-to-line with the Ø8.0 hole (printed holes come out about 0.1 small and TPU prints a hair over, so it was an interference fit), and the Ø10 flange sat only 0.15 mm off the screw bosses at 165° and 285°, so caps 3 and 4 could also rub there. The flange's 1.2 mm flat ring was an unsupported overhang in TPU.

- **Stem:** Ø7.6, `BTN_CLR` 0.4 on diameter under the hole, no wiper band. Expect about 0.2 left after print tolerances.
- **Flange:** Ø9.2 (`BTN_FL_R` 4.6, was Ø10), 0.2 straight rim, then a 45° cone up to the stem. The cone passes the hole radius exactly at the ceiling plane, so at rest the dome pushes the cap onto the hole's inner edge all round: that ring contact does the chalk sealing the V21 band did, and the cap is free once pressed. A 45° half-angle is above TPU's friction angle (about 31 to 39°), so it can't wedge.
- **Unchanged:** cap top 0.3 below the face, plunger, travel, mark inlay, front shell (the hole is still Ø8.0 with its 0.5 lead-in).
- **Checks** (manifold3d and surface sampling on the workspace tessellation, all 4 caps): no overlap with the front shell at rest or pressed 0.35; at rest the only contact is the cone on the hole edge; pressed, 0.20 radial in the bore and 0.55 to the nearest boss; plunger tip 0.10 above the PCB at full press, as before. In print orientation (top down) the only down-facing face above the bed is the mark pocket's roof, which the contrast mark fills.
- Only `button_cap_tpu.stl` and `button_mark_tpu.stl` changed. Board interface: the cap keep-out circles shrink from r 5.0 to 4.65; the board isn't affected. Renders not re-made (the cutaway labels still say *wiper band*; next render pass). Print set v16: caps + marks.

## Back-shell pocket clearance (V32 `103c0b520a382c985f73d2dd` + V33 `d95226d9992915777b6c3aab`, 12/17)

Aaron printed the full v14 set from V31: the base pockets (0.1 mm clearance) were a perfect press, the back-shell pockets needed a hair more. The back shell now has its own dialog parameter, *Back-shell pocket clearance (on diameter)* (`fitTag`, 0.2 mm), so its pockets are Ø9.725 × 3.275; the base keeps *Base pocket clearance* (`fit`, 0.1 mm, Ø9.625). Check: ray probes give r 4.862 in the shell and 4.812 in the base at every height; the shell's volume drops by exactly the four pocket rings (19.9 mm³). Only `tag_back_shell.stl` changed; board interface unchanged apart from its version id. V33 only fixes the SCT‑303 description to the new pocket size; same geometry, and the files here are exported from V33. Print set v15: back shell.

## Magnet pockets for the parts as bought (V31 `e7ff26ca5c76a14e280e8afd`, 12/15)

Aaron's K&J D62‑N52 magnets sat loose in the printed back shell. The model was still on its first guess, a Ø10 × 3 mm magnet with 0.2 mm clearance, so the pockets were Ø10.2; the D62 is 3/8 × 1/8 in = Ø9.525 × 3.175 mm, which left about 0.34 mm a side. The base takes two stacked 3/8 × 1/16 in steel discs (Amazing Magnets ZNSD063C), the same 9.525 × 3.175.

- **Feature defaults and instance:** magnet diameter 9.525, thickness 3.175, and the clearance (`fit`, only used for these pockets; the door bore has its own `DOOR_CLR`) is now 0.1 mm on diameter, relabelled *Magnet pocket clearance (on diameter)*. Pockets are Ø9.625 × 3.275 deep in the back shell and the base, so the parts sit 0.1 mm below the face. Printed holes come out about 0.1 mm small, so this prints near line‑to‑line: a snug press, still glued.
- **Walls:** the back‑shell skin over each pocket is 0.725 mm (was 0.9); it carries no load, because the magnet pulls toward the base. The wall to the door groove grows from 1.2 to about 1.5 mm.
- **HW parts:** "HW Magnet 3/8 x 1/8 in N52 (tag)" and "HW Steel discs 2 x 3/8 x 1/16 in (base)", with SCT‑304 now listing ZNSD063C. Part ids unchanged, so the Tag assembly follows.
- **Checks:** magnets and discs clear the shell and base (manifold3d on the workspace tessellation, 0 mm³); ray probes give pocket radius 4.812 at every height; volume change of each part is exactly the four pockets (60.06 mm³). Only the back shell and base STLs changed; the board interface is unchanged apart from its version id. Renders not re‑made (below render scale).
- **Print set v13:** back shell + base.

## Tag board v0.2 STEP (V30 `93aafcb062b2e4bebac7f621`, 12/12)

The 12/12 review before ordering found J1 mirrored to the panel: in the GDEY0154D67 drawing (datasheet p.6, front view, FPC at the bottom) panel pin 1 is on the left, the tail's fold back through the slot keeps it there, and J1's pad 1 is on the right. The board now wires J1 pin j to panel pin 25 − j, the panel rail caps moved to J1's right end, and it was re‑routed (`hw/tag-board/README.md`). `hw/export/tag-board.step` was re‑exported and the **Tag board (KiCad)** tab updated in place as for V27; 41 parts. Tag parts are V29's (unchanged).

Check (every board part against every tag part, manifold3d on the workspace tessellation, board at +12 mm): no overlap with the shells, door, magnets, screws, panel, foam or cell pad. Overlaps left on purpose, as in V28: 112 × cell 1.84 mm³, FH34 × FPC tail 1.13 mm³, and each board part against its own envelope in *Tag parts*.

Not modelled yet: the panel's tail is 14.3 mm long past the panel edge (drawing p.6), but the envelope's path from the slot into J1 is about 9.5 mm, so a real tail leaves about 5 mm of slack that loops under the board between the slot and J1. Check it with the first real panel.

## Shell screw as bought (V29 `9f11186f1343d775c16894f5`, 12/11)

Aaron asked whether the M2 screw model matched what was bought and whether the self-tapping point was accounted for. The bought screw is Zoro Select [1PU89](https://www.zoro.com/i/G0593013/) (Grainger MPN): a PT-style thread-forming screw for thermoplastics, M2 × 0.89 (Zoro lists 0.91), pan head 3.5 × 1.3, Torx T5, blunt point, 1.65 mm recommended pilot, ASME B18.6.3. A PT-style M2 has thread major Ø2.00–2.14, core Ø1.15, head Ø3.22–3.50 × 1.20–1.40 (CDE Fasteners Type PT pan head spec, Dec 2020). V26 drew it as a Ø2.0 flat-ended cylinder with a Ø3.8 × 1.5 head.

- **Screw (SCT-305):** head Ø3.5 × 1.3, body Ø2.0 (thread major), last 0.9 mm tapers to the Ø1.15 core (one pitch of lead; *guess*, the listing doesn't give the point). Threads not modelled, so the body still shows as a 0.15 mm overlap with the Ø1.7 pilot in an interference check: that is the thread bite, not a clash.
- **Head seat:** counterbore floor 1.8 → 1.5 mm above the back face (`SCREW_SEAT`). The head top now sits 0.2 mm below the back face (0.1 with a max-height 1.4 head), and the tip stops 0.5 mm short of the pilot-hole bottom (was 0.2 mm). A thread-forming screw that bottoms out in a blind hole stalls or pushes on the 0.6 mm skin under the front face, and 0.2 mm was inside the print and PCB tolerance.
- **Pilot:** unchanged at Ø1.7 (spec 1.65). Printed holes come out about 0.1 mm small, so it prints near the spec. Full-thread engagement in the boss is about 1.9 mm (2.8 mm from the PCB top to the tip, minus the tapered lead), about 1 × d; PT guidance for plastics is 2 × d. Fine for a clamp that only holds the shells, *guess*; the pull test still decides.
- Back shell changed (counterbore); front shell, board interface and the PCB are unchanged. Renders not re-made: the change is below render scale.

## Board STEP refresh (V28 `c4c338993c81b4ddb56f21ca`, 12/11)

The tag board was re‑placed and re‑routed for loop inductance (`hw/tag-board/README.md`, *Switching loops*): the e‑paper booster is now one cluster on the bottom at about (17, −13) mm with its caps beside it, test points TP4 and TP5 moved with it, and C4 and C5 moved by U1. `hw/export/tag-board.step` was re‑exported and the **Tag board (KiCad)** tab updated in place, as for V27. All 41 instances resolve; the +12 mm placement and SCT numbers carried over. Tag parts are V26's.

Check (every board part against every tag part, manifold3d on the workspace tessellation): no overlap with the shells, door, magnets, panel, foam or cell pad. The only overlaps are the ones left on purpose (112 × cell 1.84 mm³, FH34 × FPC tail 1.13 mm³) and each board part against its own envelope in *Tag parts* (those envelopes are suppressed in the assembly). `check_heights.py`: 0 problems.

## Board STEP refresh (V27 `73308f111382d4320d84f048`, 12/11)

The Keystone 122 model in `hw/lib` now has its arm drawn as fitted on a CR2450 (swung back about the top bend until its face is 0.03 mm off the Ø24.5 can). Before, it was in its free state, with the tip 0.8 mm inside the can's radius, which gave the 0.85 mm³ hit in the V25 check below. Re-exported `hw/export/tag-board.step` and updated the **Tag board (KiCad)** tab in place: `POST /blobelements/d/…/w/…/e/c4565569eea30973c2c363fa` with the new file and `translate=true`, `flattenAssemblies=true`. The import feature follows the new blob, and part ids, the SCT numbers, the +12 mm placement and the suppressed envelopes all carry over (41 instances checked). Tag parts are V26's.

Check: 122 against cell, cell pad, door and back shell = 0 mm³. Left on purpose: 112 × cell 1.84 mm³ (the spring preload; the 112 is drawn at free height so this number tracks the cell gap) and FH34 × FPC tail (the tail inside the connector).

## Battery cell pad (V26 `12bbf3adc82a62a484659121`, 12/11)

Aaron asked 12/11 for the coin cell to sit on the same PORON as the panel pad, and for a review of the battery door.

- **Pad:** SCT‑308, Ø23 disc cut from the 1/32 in (0.79 mm) Zoro sheet, drawn at 0.4 mm on the door's inner face and stuck there with 468MP. In the Tag assembly it is in the *Tag body* group, at identity like the rest.
- **Door:** 2.4 → 2.0 mm (back to V17's thickness), so the coin slot is 1.2 deep with a 0.8 mm floor, as on Aaron's V17 print. The cell's position is unchanged (0.6 mm under the PCB).
- **Back shell:** the door lip is 1.2 mm (`MIN_FEAT`, was 1.6) and the lug groove and its 45° roof move 0.4 mm toward the back face. The Keystone 122 pocket floor stays at the same height.
- **Why not a pocket in the door:** its inner face prints on the bed, so a pocket would print as a 23 mm bridge.
- **Checks (manifold3d on the workspace STLs):** door, pad, cell, contacts, magnets and shell don't overlap. Entry angle: the door slides out freely. Locked: it can push in the full 0.3 mm play. Turning: the lugs hit only the detent ridge (0.1 mm over the play), and turning past lock is blocked. Mates all solve.
- **Review, no other change needed:** the lugs, play, detent and stop are the V17 ones Aaron printed and liked. A reversed cell can't hurt anything: both contacts land on the can, so VBAT and GND short through the can with no cell in the loop. Locked shows on the back: the slot points at the ±x magnets.
- **Changed print parts:** back shell, door.

## Routed KiCad board (V25 `3dd8a08e4f15eb12311e669d`, 12/11)

The routed board STEP (`hw/export/tag-board.step`, PR 17) is imported as the **Tag board (KiCad)** Part Studio (flattened, 41 parts) and placed in the **PCB assembly** tab at z +12 mm (the KiCad export has the board bottom at z = 0, tag centre at x = y = 0). The CAD envelopes in that tab (PCB, FPC connector, Keystone 112/122, domes) are suppressed, not deleted. The board, FH34, 112, 122 and domes carry SCT‑201…205 in their properties. The other components appear under their KiCad footprint names; the electrical BOM comes from KiCad.

Interference check (manifold3d boolean of every board part against the Tag parts in Assembled layout): the board, the module and every passive clear the shells, posts, pins, magnets, screws, foam and e‑paper. Three overlaps, all at contacts:
- Keystone 112 envelope × CR2450: 1.84 mm³, 0.46 mm deep across the envelope block. This is the designed spring preload (0.4 mm); the envelope is a solid block at free height.
- (Fixed in V27.) Keystone 122 envelope × CR2450: 0.85 mm³, at r ≈ 9.7–12.25 mm, z 7.3–9.0. The real part is a finger that rides on the can, but the KiCad envelope reaches inside the cell's radius. Check the envelope shape against the catalog drawing (the CAD model of the 122 doesn't overlap).
- FH34 × e‑paper FPC tail: 1.13 mm³, the tail inside the connector (expected).

To update: re‑export the STEP and update the tab in place (API call under V27 above, or right‑click the "Tag board (KiCad)" tab → *Update* in the browser); the +12 mm placement carries over.

## Part numbers and BOM (V24 `f1d0897d13cd8739e6f2d25f`, 12/11)

Aaron picked this scheme 12/11. Part numbers come from `info()` in [`onshape/sct_features.fs`](onshape/sct_features.fs); Vendor holds the maker and **Title 1 holds the vendor's own part number**. Geometry unchanged (part ids and bounding boxes checked before/after). The multi‑level BOM from the Tag assembly is in [`../bom/onshape-bom.csv`](../bom/onshape-bom.csv).

| Range | What | Numbers |
|---|---|---|
| SCT‑100 | Tag assembly (top) | |
| SCT‑101…110 | Made here (printed now, moulded later) | 101 base, 102 back shell, 103 front shell, 104 battery door, 105 bezel ring, 106 button cap, 107 button mark, 108 lens (cut from sheet), 109 start chip S, 110 start chip TOP |
| SCT‑200 | PCB assembly (own tab, nested in the Tag assembly) | 201 bare PCB (`hw/tag-board`), 202 FPC connector, 203 Keystone 112, 204 Keystone 122, 205 snap dome |
| SCT‑301…308 | Bought hardware | 301 e‑paper module, 302 foam pad, 303 tag magnet, 304 base steel disc, 305 M2×10 screw, 306 wood screw, 307 CR2450, 308 cell pad (V26) |

The e‑paper FPC tail is excluded from the BOM (part of SCT‑301). Only the parts the CAD models are in SCT‑200; the full electrical BOM comes from KiCad.

## Tag assembly (V23 `3bd9b845ee2634557064a62b`, 12/11)

The "Tag assembly" tab (was the empty "Assembly 1", element `709d5cd0f8a72de7f4900884`) puts the tag on its base for fit checks, motion and the BOM. It references the Tag parts Part Studio in the workspace (Assembled layout), so it follows every new Part Studio change; mates may need a look after big feature changes. Start chips are left out (separate accessory).

- **Placement:** every instance sits at its Part Studio position (identity transform). Base is fixed.
- **Repeated parts:** copy #1 of each (button cap + mark, tag magnet, base disc, snap dome, M2 screw) is inserted N times, rotated about Z (90° steps; 120° for the screws). The Part Studio's copies 2..N aren't used. This makes the BOM roll up to 21 lines with quantities.
- **Groups:** *Base set* (base, 4 discs, wood screw), *Tag body* (shells, lens, e‑paper, foam, FPC tail, cell, cell pad (V26), magnets, M2 screws and, since V24, the PCB assembly), *Button 1–4* (cap + mark).
- **Mates** (connectors on circle centres on the tag axis, z = 4 mm, Z up):

| Mate | Type | Limits | Meaning |
|---|---|---|---|
| Tag on base (magnetic seat) | Cylindrical, base → back shell | Z 0…40 mm | lift the tag off; rotation free (detents pick the 90° steps) |
| Bezel twist‑lock | Revolute, back shell → bezel | 0…30° | 0 = locked, +30° (CCW from the front) = entry slots |
| Battery door bayonet | Revolute, back shell → door | −90…0° | 0 = locked, −90° = lugs in the entry notches |
| Button n travel | Slider, front‑shell hole → cap | −0.35…0 mm | press travel to the dome |

- **Interference:** the assembly is the Part Studio's Assembled layout at identity, so the V22 boolean check (shells, door, cell, contacts clear) holds.
- **KiCad board:** not inserted yet. `hw/tag-board` has no exported STEP while routing is in progress. When it does, insert the STEP into the **PCB assembly** tab (V24) in place of the PCB envelope and the modelled connector, contacts and domes, keeping it at the same origin.
- **Exploded view:** the API can't create one, so make it in the browser: Exploded view panel → *New* → steps of *Translate along Z*: base set −25 mm; door −15; back shell group stays; front shell + buttons +15; bezel +25; lens/e‑paper/foam +8 (pick per group). Save it as "Exploded".
- **Making the BOM:** the BOM tab (or Export → BOM CSV, multi‑level) lists part number, name, vendor, vendor part no. (Title 1) and quantity.

**V22 `28816cc6ef3b7cf94bba526f` (12/11):** back shell only. The battery door bore now runs up to the 45° groove roof. Before, a 0.15 mm ring was left floating between the bore top and the roof (V19 + V20; Aaron spotted it). Fit unchanged: door, cell, contacts and shells interference-free.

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

**Status (12/08):** built. The Feature Studio "SCT features" in Aaron's document holds [`onshape/sct_features.fs`](onshape/sct_features.fs). The "Tag parts" Part Studio (named "Part Studio 1" until 12/11) has one feature, "Smart Climb Tag parts", that builds all the printable parts (plus the HW reference parts in Assembled layout; V3 `ee72ca1edacbaa926e52e2d1` is the latest version). Its dialog has: layout (Print / Assembled), tag diameter, base diameter, magnet diameter / thickness / pitch radius, and press-fit clearance. Bounding boxes match the CadQuery STLs. To change the code, edit the .fs here, paste it into the Feature Studio, then update the feature to the new version.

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
