---
title: Product renders
nav_order: 2
---

# Product renders
{: .no_toc }

Concept renders of the magnet-snap tag (D‑13) with B/W e‑paper (D‑1). They come from a rough Blender model built from the guessed dimensions in [Mechanical](mechanical.html). They show the idea, not a finished design: surfaces, radii and button shapes will change once the real CAD exists.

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

## Exploded

From the bottom: base cup with screw and 4 steel discs, back shell and battery door, 4 disc magnets, CR2450, PCB (BLE module and accelerometer underneath), e‑paper with its FPC tail, lens, front shell with bezel ring and buttons.

![Exploded view of every part](assets/renders/exploded-v2.jpg)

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
