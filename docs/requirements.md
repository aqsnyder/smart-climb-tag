---
title: Requirements
nav_order: 3
---

# Requirements
{: .no_toc }

Numbered so code, tests and decisions can cite them. **Must** = v1 pilot blocker, **Should** = v1 if cheap, **Could** = later. Numbers in *italics* are first guesses to validate.

1. TOC
{:toc}

## Functional

| ID | Pri | Requirement |
|---|---|---|
| F‑1 | Must | Show setter grade, readable from *3 m* (grade glyph ≥ *14 mm* tall). |
| F‑2 | Must | Show community average (or median) and vote count. |
| F‑3 | Must | Show a vote distribution (histogram) of at least *7* bins around the setter grade. |
| F‑4 | Must | Climber can submit a grade vote on the tag without a phone. |
| F‑5 | Must | Setter can assign, edit and retire a route from a phone over BLE. |
| F‑6 | Must | Only authorised setters (gym key) can write route data or wipe votes. |
| F‑7 | Must | Tag shows a pairing QR on demand (hold ✓ 2 s) so the setter app connects to exactly that tag; app "identify" flashes the screen. |
| F‑8 | Must | Votes persist through battery removal (stored in flash). |
| F‑9 | Should | Support grade scales: V‑scale, Font, and custom circuits (colour bands, ranges like "V2–V4"). |
| F‑10 | Should | Show hold colour (as text or colour bezel) and setter initials and set date. |
| F‑11 | Should | Broadcast a summary (route, grade, votes, battery) in advertising so the app can inventory a wall without connecting. |
| F‑12 | Should | Over‑the‑air firmware update. |
| F‑13 | Could | "I sent it" ascent counter. |
| F‑14 | Could | Climber app: find routes by name, colour, grade or zone, used off the mat; no scan‑at‑the‑wall feature. |
| F‑15 | Could | Gateway that scans all tags and feeds a gym dashboard. |

## Physical

| ID | Pri | Requirement |
|---|---|---|
| P‑1 | Must | Mounts with tools setters already carry: impact driver and wood screws into plywood. One screw preferred. |
| P‑2 | Must | Tag separates from the base without tools for a setter, but not by a casual tug (magnet pull‑off ≥ *30 N* + cup lip against side loads). |
| P‑3 | Must | Survives a fall, a kick from a climbing shoe, and a brush: *1.5 m* drop onto padded mat, *50 N* side load on the base. |
| P‑4 | Must | Chalk‑tolerant: buttons and screen keep working with chalk dust; target *IP5X*‑ish dust ingress, splash resistant. |
| P‑5 | Must | Low profile: ≤ *20 mm* proud of the wall including base, no sharp edges. |
| P‑6 | Should | Footprint ≤ *75 mm* diameter so it fits between holds. |
| P‑7 | Should | Base can also bolt into an existing 3/8"‑16 T‑nut (common hold insert) as a zero‑drill option. |
| P‑9 | Must | Tag can be mounted at any of 4 rotations; the screen reads upright automatically (accelerometer). |
| P‑8 | Could | Theft deterrent: optional security screw locks the tag to the base. |

## Power

| ID | Pri | Requirement |
|---|---|---|
| E‑1 | Must | Runtime ≥ *12 months* at *40 interactions/day*; target *2+ years*. |
| E‑2 | Must | Battery service in < *1 minute* with no tools beyond a coin, or charging in batches off the wall. |
| E‑3 | Must | Report battery level to the app and show a low battery glyph *4 weeks* before empty. |
| E‑4 | Must | Screen keeps showing the last image with zero power (e‑paper). |

## Cost & manufacturing

| ID | Pri | Requirement |
|---|---|---|
| C‑1 | Must | BOM + assembly ≤ *$15* per tag at *500* units (see [Cost](cost.html)). |
| C‑2 | Should | Base ≤ *$1.50* so gyms can leave many bases on the wall. |
| C‑3 | Should | Use a pre‑certified BLE module for v1 to avoid intentional‑radiator certification cost. |

## Software

| ID | Pri | Requirement |
|---|---|---|
| S‑1 | Must | Setter app on iOS and Android (Web Bluetooth does not work in iOS Safari, so a native or cross‑platform app). |
| S‑2 | Must | App works offline on the gym floor; sync between setters is optional. |
| S‑3 | Must | Assigning a route to a tag takes < *30 s* end to end. |
| S‑4 | Should | Reset‑night batch mode: retire all routes in a zone in one flow. |
| S‑5 | Should | Export route + vote history as CSV. |
