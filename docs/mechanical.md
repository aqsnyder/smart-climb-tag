---
title: Mechanical & mounting
nav_order: 4
---

# Mechanical & mounting
{: .no_toc }

1. TOC
{:toc}

![Exploded side section of base and tag](assets/img/mount-exploded.svg)

## Two‑piece concept

**Base** (stays on the wall, cheap, many of them) + **Tag** (the electronics, moves between problems).

| Part | Proposal | Why |
|---|---|---|
| Base material | Glass‑filled nylon or PC, injection moulded; 3D‑printed PETG/ASA for prototypes | Tough, cheap, takes a screw load |
| Base size | Ø64 × 5 mm | Fits between holds; thin so the tag sits low |
| Fixing | One countersunk #10 / 5 mm wood screw through the centre | Setters already carry these and an impact driver (P‑1) |
| Anti‑rotation | Two small spurs on the back bite the plywood | One screw alone would let the base spin |
| Alt. fixing | 3/8"‑16 socket cap bolt into an existing T‑nut | Zero drilling; uses the hold grid (P‑7) |
| Retention | Magnets for pull‑in + 3‑lug bayonet, 20° twist with a detent | Magnets alone get knocked off by feet and brushes |
| Magnets | 3 × N52 Ø6 × 2 mm in the **tag**, steel strike plates in the **base** | Keeps the base at ~$1 and avoids magnets collecting screws and chalk on the wall |
| Orientation | "UP" arrow on the base face | Bayonet only seats one way, so the screen is always level |
| Theft deterrent | Optional M2.5 security‑Torx grub screw through the tag rim into the base | For gyms that see tags walk off (P‑8) |

{: .guess }
Magnet size, lug angle and wall thickness are first guesses. Prototype step: print 5 bases with different lug angles and detent heights, then hand them to setters and ask them to break them.

## Tag stack (front to back)

| Layer | Thickness (mm, guess) |
|---|---|
| PC lens, recessed 1 mm behind the bezel so a brush or shoe does not scrape it | 1.0 |
| E‑paper panel | 1.0 |
| Foam spacer | 0.5 |
| PCB with module, driver passives, switches | 1.0 + 2.5 |
| CR2450 in holder | 5.5 |
| Back shell with twist battery door + O‑ring | 1.5 |
| **Tag total** | **≈ 13** |
| Base | 5 |
| **Proud of wall** | **≈ 18** (P‑5 target ≤ 20) |

The battery door faces the base, so nobody on the mat can open it. Pulling the tag off the wall is the only way in.

## Buttons and sealing

- Three tact switches with long travel under a moulded silicone or TPU membrane, like a car key fob. Chalk can't get into the switch, and they work with sweaty or chalky fingers.
- Capacitive touch is cheaper and has no moving parts, but chalk, sweat and gloves make it unreliable, and it costs idle current. Keep it as a fallback idea only.
- O‑ring on the battery door and a gasket around the lens give splash resistance if someone wipes the tags down.

## Start markers

![Wall layout with tag and start chips](assets/img/wall-layout.svg)

{: .decision }
v1: one smart tag per problem, placed by the start, plus optional **passive start chips** in the route colour. A second electronic tag for start holds costs double for information a ¢10 chip can carry. Revisit for comps.

## Colour bezel ring

Gyms with colour circuits want the tag to match the holds. Colour e‑paper (red/yellow, or the 6‑colour panels) is slower to refresh and costs more. A snap‑in coloured bezel ring is a cheaper fix: setters keep a bin of rings in the 8–10 hold colours and swap them at reset. The app also writes the colour name on screen, for colour‑blind climbers.

## Robustness checks for the prototype

1. Drop from 1.5 m onto a crash pad and onto concrete, 10 times each.
2. Kick test: swing a climbing shoe into the tag; it must stay on the base.
3. Brush test: 100 strokes with a boar's hair brush across the face.
4. Chalk test: buttons pressed 1,000 times with chalky fingers, then check for dust inside.
5. Pull test: the force to remove an unlocked tag vs a locked tag (target: unlocked ≥ 10 N, locked ≥ 50 N).

## CAD next steps

- Model in Fusion 360, Onshape, or CadQuery. CadQuery keeps the CAD in the repo as code, which suits a Claude Code session (see [Roadmap](roadmap.html)).
- Export STEP for the KiCad 3D view, so the board outline and mounting holes come from the enclosure, not the other way round.
