---
title: Product renders
nav_order: 2
---

# Product renders
{: .no_toc }

Every image on this page is rendered from the Onshape model (currently V18; the buttons close-up is V21), so it matches the CAD: the printed parts and the bought hardware, in their CAD positions. Only the wall, holds and lighting are scene dressing.

1. TOC
{:toc}

## On the wall

![Tag on its base on a plywood wall, next to orange holds](assets/renders/hero-wall-v3.jpg)

![Wider view: tag beside the start holds with an S start chip](assets/renders/wall-context-v3.jpg)

## Low profile

About 16 mm proud of the wall: the base is a shallow cup and the tag nests inside its lip.

![Side profile of the tag on the wall](assets/renders/profile-v3.jpg)

## Front and back

![Front of the tag: e-paper grade screen, four edge buttons, orange bezel ring](assets/renders/studio-front-v3.jpg)

The back faces the base. Four disc magnets sit flush in the back, around the coin-slot door over the CR2450.

![Back of the tag with the battery door](assets/renders/studio-back-v3.jpg)

## From the CAD

![Tag on its base, rendered from the Onshape model](assets/renders/cad-front-v3.jpg)

## Exploded

Rendered straight from the Onshape model (every part and the bought hardware, in their CAD positions), so it always matches the CAD. Made with `renders/fetch_cad.py <version>` and `renders/render_cad.py`.

![Exploded view of every part, labelled](assets/renders/exploded-v3.jpg)

### Button and bezel section

A cut through one edge button. The metal snap dome sits on a PCB pad. The TPU cap goes in from inside the front shell: its flange stops under the shell ceiling, and its plunger nub rests on the dome. The colour bezel's bead clicks into the groove around the front‑shell step.

![Section through one button: dome, TPU cap, front shell step and bezel](assets/renders/button-stack-v3.jpg)

### Screen stack

How the e‑paper is held (V10). Four L‑shaped ribs under the front‑shell ceiling locate the glass edges with 0.15 mm clearance, so the window lines up with the active area through one part. A 1 mm PORON foam pad on the PCB, compressed to 0.6 mm, pushes the panel up against the lens, which is bonded to the shell with a 0.13 mm adhesive frame. The M2 screws clamp the PCB, never the glass. The FPC tail folds down through a 13 × 1.4 mm slot in the PCB to a connector on its back, outside the coin cell. *Guess:* the FPC exit side and length depend on the panel chosen (Q‑11).

![Section through the screen stack: lens, e-paper panel, foam pad, PCB, FPC and connector](assets/renders/screen-stack-v3.jpg)

## The base on its own

One countersunk screw, four steel discs flush in the floor, four detent bumps at 45°. No thumb notch: you grip the tag's side wall.

![Empty base screwed to the wall](assets/renders/base-on-wall-v3.jpg)

## Colour rings

One tag design, with a snap-in bezel ring to match each circuit colour.

![Five tags with yellow, green, orange, blue and purple bezel rings](assets/renders/lineup-v3.jpg)

## Regenerating

The renders are code. After a new Onshape version, fetch its parts and re-render:

```bash
pip install bpy cairosvg pillow   # Blender as a Python module (~430 MB)
python3 renders/make_screens.py /tmp/tex
python3 renders/fetch_cad.py <onshape version id> /tmp/cad           # every part, Assembled layout
SAMPLES=96 RES=1600x1000 python3 renders/render_cad.py /tmp/cad docs/assets/renders /tmp/tex            # all views
python3 renders/render_cad.py /tmp/cad docs/assets/renders /tmp/tex exploded buttons                    # just some
```

`renders/render_tag.py` holds the old hand-built concept model. It is no longer used for the site, but `render_cad.py` borrows its materials and scenes.
