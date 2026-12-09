---
title: Product renders
nav_order: 2
---

# Product renders
{: .no_toc }

Concept renders of the magnet-snap tag (D‑13) with B/W e‑paper (D‑1). They come from a rough Blender model built from the guessed dimensions in [Mechanical](mechanical.html). They show the idea, not a finished design. The exploded view and button section below are the exception: they are rendered from the Onshape model itself.

1. TOC
{:toc}

## On the wall

![Tag on its base on a plywood wall, next to orange holds](assets/renders/hero-wall-v2.jpg)

![Wider view: tag beside the start holds with an S start chip](assets/renders/wall-context-v2.jpg)

## Low profile

About 16 mm proud of the wall: the base is a shallow cup and the tag nests inside its lip.

![Side profile of the tag on the wall](assets/renders/profile-v2.jpg)

## Front and back

![Front of the tag: e-paper grade screen, four edge buttons, orange bezel ring](assets/renders/studio-front-v2.jpg)

The back faces the base. Four disc magnets sit flush in the back, around the coin-slot door over the CR2450.

![Back of the tag with the battery door](assets/renders/studio-back-v2.jpg)

## From the CAD

![Tag on its base, rendered from the Onshape model](assets/renders/cad-front-v3.jpg)

## Exploded

Rendered straight from the Onshape model (every part and the bought hardware, in their CAD positions), so it always matches the CAD. Made with `renders/fetch_cad.py <version>` and `renders/render_cad.py`.

![Exploded view of every part, labelled](assets/renders/exploded-v3.jpg)

### Button and bezel section

A cut through one edge button. The metal snap dome sits on a PCB pad. The TPU cap goes in from inside the front shell: its flange stops under the shell ceiling, and its plunger nub rests on the dome. The colour bezel's bead clicks into the groove around the front‑shell step.

![Section through one button: dome, TPU cap, front shell step and bezel](assets/renders/button-stack-v3.jpg)

## The base on its own

One countersunk screw, four steel discs flush in the floor, four detent bumps and a thumb notch in the lip.

![Empty base screwed to the wall](assets/renders/base-on-wall-v2.jpg)

## Colour rings

One tag design, with a snap-in bezel ring to match each circuit colour.

![Five tags with yellow, green, orange, blue and purple bezel rings](assets/renders/lineup-v2.jpg)

## Regenerating

The model and renders are code, so a later session can change a dimension and re-render:

```bash
pip install bpy cairosvg          # Blender as a Python module (~430 MB)
python3 renders/make_screens.py /tmp/tex
SAMPLES=64 RES=1400x875 python3 renders/render_tag.py docs/assets/renders /tmp/tex   # all views
python3 renders/render_tag.py docs/assets/renders /tmp/tex hero exploded           # just some
```
