---
title: Mechanical & mounting
nav_order: 5
---

# Mechanical & mounting
{: .no_toc }

1. TOC
{:toc}

![Side section of the magnet snap mount, with a numbered legend and a front view of the base](assets/img/mount-section.svg)

## Two‑piece concept

**Base** (stays on the wall, cheap, many of them) + **Tag** (the electronics, moves between problems).

| Part | Proposal | Why |
|---|---|---|
| Base material | Glass‑filled nylon or PC, injection moulded; 3D‑printed PETG/ASA for prototypes | Tough, cheap, takes a screw load |
| Base size | Ø≈76 mm cup: 3 mm floor + 2 mm lip; the Ø70 tag nests inside | Fits between holds; the lip adds no height because the tag sits inside it |
| Fixing | One countersunk #10 / 5 mm wood screw through the centre | Setters already carry these and an impact driver (P‑1) |
| Anti‑rotation | None while the base is 3D printed (Aaron 12/09): spurs would need supports. Add double‑sided tape or a second screw if a base spins; revisit spurs for the moulded base | One screw alone could let the base spin |
| Alt. fixing | 3/8"‑16 socket cap bolt into an existing T‑nut | Zero drilling; uses the hold grid (P‑7) |
| Retention | **Magnet only**: 4 disc magnets in the tag snap onto 4 discs in the base floor. No twist, no alignment. | Setter just slaps it on (Aaron's idea, D‑13; discs from D‑16) |
| Magnet | 4 × 3/8 × 1/8 in (Ø9.525 × 3.175 mm) N52 discs (K&J D62‑N52) on a 20.5 mm pitch radius at N/E/S/W, in Ø9.725 pockets open to the back (snug press plus glue; base pockets Ø9.625. V32 after Aaron's v14 print: the base fit perfectly, the shell needed a hair more. V31, Aaron 12/15: the model had Ø10 × 3 until then, so the pockets were Ø10.2 and the magnets sat loose). About 1.5 mm wall to the battery‑door groove | Stock parts; a ring magnet is a rarer part and chips easily. At r = 19 mm (Onshape V4) the wall to the door recess was only 0.3 mm, so V5 moved them out |
| Base discs | 4 stacks of two 3/8 × 1/16 in steel discs (same 9.525 × 3.175 mm as the magnet), 0.1 mm below the base floor under the tag magnets. **Steel** (Aaron, 12/09), with magnets as the fallback if the pull test is weak | Steel keeps magnets off the wall, where they would collect screws and chalk; magnet‑to‑magnet pulls harder and helps square the tag |
| Side load | Base is a shallow **cup with a 2 mm lip**; the tag nests inside it | Kicks and brushes push against the lip instead of shearing the magnet. A magnet holds far less in shear (friction only) than in pull |
| Rotation | 4 soft detents (bumps on the base, dimples on the tag) so the tag settles at a 90° step; a TPU friction ring stops it spinning. V13: each bump is a Ø4 × 0.8 mm rounded frustum (was a Ø2.4 spike), each dimple a 45° cone with 0.3 mm clearance | The screen rotates in 90° steps, so the tag only has to land roughly square |
| Orientation | **Accelerometer** on the tag reads gravity and rotates the screen and button roles (see [On‑tag UI](tag-ui.html#orientation)) | No "UP" arrow, no twisting, any of 4 positions works |
| Removal | Grip the tag's side wall (10 mm proud of the lip) and pull straight off; twist against the detents if the pull is stiff. No thumb notch (Aaron, 12/09) | Needs a deliberate pull, not a sideways knock |
| Theft deterrent | Optional M2.5 security‑Torx grub screw through the lip into the tag rim | For gyms that see tags walk off (P‑8). The accelerometer can also log "removed" events |

{: .guess }
Magnet size, lip height and pull force are first guesses. Target pull‑off ≥ 30 N (guess) so a fall onto it does not knock it off but a setter can still pull it. Prototype step: compare steel and magnet discs in the base, print bases with 1.5/2/3 mm lips, and let setters try to kick them off.

{: .question }
Magnet‑only makes tags easier to pocket. If theft is a problem at this gym (Q‑7), keep the optional security grub screw through the lip.

## Tag stack (front to back)

| Layer | Thickness (mm, Onshape V10) |
|---|---|
| PC lens on a 0.13 mm adhesive frame, 1.2 mm below the shell face so a brush or shoe does not scrape it | 0.8 + 0.15 |
| E‑paper panel, located by 4 ribs in the front shell | 1.0 |
| PORON foam pad, 1.0 mm compressed to 0.6 | 0.6 |
| PCB (FPC slot, connector on the back). Clamped, never threaded into: 3 pads in the front shell and 3 posts in the back shell, plus a boss‑to‑post sandwich at each of the 3 M2 shell screws (45/165/285°, r 28.5 mm), which pass through Ø2.5 mm clearance holes with 3.25 mm of board outside them (V12). Located by a round Ø2 mm pin and a slotted pin in Ø2.2 mm board holes (V13; were Ø1.5 pins) | 1.0 |
| CR2450 on the battery door, negative face up, 1.0 mm below the PCB; spring contacts on the PCB bottom (centre spring on the negative face, side finger on the can) | 5.0 |
| Back shell floor with magnets | 4.0 |
| **Tag total** (back shell 6.5 + front shell 6.1 + bezel 0.6) | **13.2** |
| Base floor (the lip overlaps the tag) | 4 |
| **Proud of wall** | **17.0** (P‑5 target ≤ 20) |

The battery door faces the base, so nobody on the mat can open it. Pulling the tag off the wall is the only way in.

**Shell alignment (V13 lip, V18 key):** the back shell's 0.8 mm lip slides inside the front-shell wall, so the halves centre themselves and the screws only clamp. Since V18 one tab inside the front-shell rim at +y drops into a notch in the lip, so the halves go together one way only, with the screw holes lined up. A small tick on the outside of both shells at the same spot lets you line them up by eye first.

**Battery door (V14, Aaron 12/10):** a quarter‑turn bayonet, since a printed press fit wears out after a few swaps. The door is a flat Ø26 × 2.0 mm disc (2.4 in V20–V25, which lifted the cell so the Keystone 112 spring has preload; V26 gave 0.4 mm of that back to a foam pad), flush with the tag back, with two lugs (30° wide, 1 mm radial, 0.75 mm tall) on its inner edge. Drop it in with the lugs in the two notches, push, and turn 90° with a coin in the slot (1.9 × 1.2 mm deep since V17, so a quarter's edge or a flat screwdriver bites). The lugs run in a groove behind a 1.2 mm lip of the back shell (1.6 in V20–V25; 1.2 is `MIN_FEAT`, so the door can't get thinner) and stop against the end of the groove; just before the stop they ride over a small rounded ridge (0.35 mm), which clicks and keeps the door shut. The coin cell's spring contact pushes the door outward, which loads the lug against the lip and the ridge. No O‑ring: the tag lives indoors (Aaron). It's a set of lugs, not a helical thread, so it prints cleanly at this size: the door prints inner face down (lugs on the plate), and the roof over the groove in the back shell slopes at 45° (V19), so it prints without bridging. *Guess:* lug size and ridge height need a test print and 50 or so open/close cycles.

**Cell pad (V26, Aaron 12/11):** the CR2450 sits on a Ø23 disc of the same 1/32 in PORON sheet as the panel pad (SCT‑308), stuck to the door with a scrap of the lens's 3M 468MP. The cell stays where V20 put it. The pad and the 112 are in series, so they share one force and the 0.4 mm of extra squeeze goes mostly into the softer of the two; either way the print stack‑up (±0.2 mm) can no longer leave the 112 without preload or bottom it out hard, and a knock lands on foam, not on the contact. Locked or open is easy to read on the back: locked, the coin slot points at the left and right magnets (with "up" at the top); open, it points up and down. *Guess:* the force split between the pad and the 112; bench test: door shut, shake and tap the tag, log VBAT for dropouts.

## Buttons and sealing

- Four buttons, one at the middle of each screen edge (D‑16, see [orientation](tag-ui.html#orientation)). They sit clear of the e‑paper module, which the old corner positions hit.
- **Click and rebound: 5 mm metal snap domes** on the PCB, one under each button. A TPU cap with a short plunger presses the dome, which buckles with a crisp click (about 0.2 mm travel, 1.6–2.5 N, a few hundred thousand cycles is typical for stainless domes, *guess* until a part is picked) and snaps back, pushing the cap up. Domes come on adhesive sheets, so they also seal the contact pads from chalk. Low‑profile SMD tact switches (for example 6 × 6 mm, 2.5 N) are the fallback if domes are hard to source.
- In the prototype the cap is a printed TPU 95A part, and the model leaves 0.1 mm between the plunger and the dome. Production would use one moulded silicone keypad, like a car key fob.
- Capacitive touch is cheaper and has no moving parts, but chalk, sweat and gloves make it unreliable, and it costs idle current. Keep it as a fallback idea only.

### Chalk (Aaron, 12/11)

Climbers' hands are chalky (magnesium carbonate dust), so the rule is: no open path to the board, and faces that wipe clean.

- **Buttons (V34):** the V21 wiper band (line‑to‑line with the Ø8 hole) made the printed caps bind, so the TPU stem is now Ø7.6, 0.4 mm under the hole on diameter. Chalk is kept out at rest instead: the flange top is a 45° cone that the dome pushes onto the hole's inner edge all round, and it lifts off only while the button is pressed. The cone also prints top‑down with no flat overhang (Aaron's v14 caps had a poor flange). *Guess:* the seal depends on the dome's return force seating the cone; if chalk gets past, the next step is a 0.2 mm 45° chamfer on the hole's inner edge so the cone seats on a face, not a corner. Production: a moulded silicone keypad with a sealed membrane.
- **Lens:** bonded with a closed 468MP frame all the way round, no gaps.
- **Shell seam:** the back‑shell lip (V13) sits inside the front‑shell wall, so there's no straight path in. The 1.6 mm front wall is too thin for a gasket groove. If dust gets in during the chalk test, a 0.5 mm closed‑cell foam ring stuck to the back‑shell rim seals it without a CAD change.
- **Battery door and bezel:** outside the electronics; their gaps lead nowhere.
- **Surfaces:** the front face prints face down, so it is smooth from the plate and wipes clean; the window well has rounded corners (no dust corners).
- **Cleaning:** dry soft brush or a damp cloth. No compressed air, which drives dust into gaps.

## Start markers

![Wall layout with tag and start chips](assets/img/wall-layout.svg)

{: .decision }
v1: one smart tag per problem, placed by the start, plus optional **passive start chips** in the route colour. A second electronic tag for start holds costs double for information a ¢10 chip can carry. Revisit for comps.

## Colour bezel ring

Gyms with colour circuits want the tag to match the holds. Colour e‑paper (red/yellow, or the 6‑colour panels) is slower to refresh and costs more. A snap‑in coloured bezel ring is a cheaper fix: setters keep a bin of rings in the 8–10 hold colours and swap them at reset.

**How it stays on (D‑16; twist‑lock since V16, Aaron 12/10):** the push‑on snaps of V14/V15 failed on the print: the tabs were too small and the thin ring flexed. The ring is now a stiff band with a 2 mm wall that sits *outside* the front shell's top edge (Ø74.2 overall, 0.6 mm proud of the face), with a small flange over a 45° chamfer on the shell's top edge. Three lugs on its inside (25° wide, 1 mm deep, 1.2 mm tall plus a 45° underside) drop down three entry slots in the shell wall. A 30° clockwise turn (seen from the front) carries them into L‑grooves under a flat retention face, over a detent bump that the stiff ring has to ovalise 0.3 mm to pass, to a hard stop. To swap colours, turn it back 30° and lift. Nothing depends on the ring flexing, every feature is at least 1 mm, and the tag stays closed. Print the ring in PETG.

Printing: the front shell still prints face down with no supports. The slots open onto the plate, the grooves have a flat top (facing up in the print) and a 45° floor, and the top chamfer is 45°. The ring prints bottom down: its lugs sit on the plate with 45° undersides, and the flange underside is 45°. The ring clears the base lip because it sits about 7 mm above it. *Guess:* the 0.3 mm detent and 0.1 mm bore clearance need a test print.


## Robustness checks for the prototype

1. Drop from 1.5 m onto a crash pad and onto concrete, 10 times each.
2. Kick test: swing a climbing shoe into the tag; it must stay on the base.
3. Brush test: 100 strokes with a boar's hair brush across the face.
4. Chalk test: buttons pressed 1,000 times with chalky fingers, then check for dust inside.
5. Pull test: straight pull‑off force (target ≥ 30 N, guess) and sideways force to pop it over the lip (target ≥ 50 N).

## Printable prototype

First printable parts (CadQuery, STL + STEP) are in [`mechanical/`](https://github.com/aqsnyder/smart-climb-tag/tree/main/mechanical), with a parts and hardware list. The print version uses 4 disc magnets (Ø10 × 3 mm in D‑16; 3/8 × 1/8 in since V31), which replaced the ring magnet first proposed in D‑13.

## Design rules for the CAD

- **Base goes on level (V14).** The tag's 90° detents and screen steps only look square if the base is. The base turns on its single screw until it is tight, so it is levelled at install with the tag's live tilt reading ([install mode](tag-ui.html#install-mode-level-the-base-firmware-note)). A notch across the base lip marks "up" for a rough start.
- **Soft edges.** Outer edges a climber could step or land on are rounded (base lip R1.5, bezel crown R1.5), and so are the screen window corners (R2). Aaron, 12/09.
- **Design for injection moulding from now on.** Prototypes are printed, but every new feature should be mouldable without a redesign: 1–2° draft on walls parallel to the pull direction (more on textured faces), even wall thickness of about 1.5–2 mm with ribs instead of thick sections, no undercuts except the bezel snap bead and its groove (a bump‑off or a side action in the tool), radiused inside corners (≥ 0.5 × wall), and bosses tied to walls with gussets. The current Onshape parts have no draft yet. *Guess:* adding draft will move the shell walls by about 0.1–0.2 mm, so keep 0.3 mm clearance around the e‑paper and PCB.
- **Walls for printing.** Keep at least 1.2 mm (3 perimeters at 0.4 mm) between any two cut features. V4 had 0.3 mm between the magnet pockets and the battery‑door recess; V5 fixed it.
- **Minimum printed feature 1.2 mm, and no floating overhangs (V13, after Aaron's first test print, 12/10).** Every rib, pin, post wall and bump is at least 1.2 mm across (`MIN_FEAT` in the .fs). Nothing may hang in the air in the print orientation: the e‑paper corner ribs used to run under the lens pocket and printed as a floating overhang, so their x‑legs now stop at the pocket edge (each still grips 1.65 mm of glass near its corner). Overhangs that remain are 45° or steeper (detent dimples, the bezel grooves and lugs). From V14 no printed part needs supports.
- **Shells locate on a lip, not on the screws (V13).** The inner 1.2 mm of the back‑shell wall stands 0.8 mm proud of the rim and fits inside the front‑shell wall with 0.15 mm radial clearance (0.4 mm lead‑in on the lip, 0.3 mm on the wall). The screws only clamp. The 1.6 mm front wall is too thin to split into a lip and a groove, so the back wall is thickened inward to 2.95 mm instead; the board's bottom side has 0.7 mm of room over that ring (`board_interface.json`). *Guess:* for moulding, core that thick ring out from the inside with ribs.

## CAD next steps

- Model in Fusion 360, Onshape, or CadQuery. CadQuery keeps the CAD in the repo as code, which suits a Claude Code session (see [Roadmap](roadmap.html)).
- Export STEP for the KiCad 3D view, so the board outline and mounting holes come from the enclosure, not the other way round.
