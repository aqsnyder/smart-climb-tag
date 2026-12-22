---
title: On‑tag UI
nav_order: 8
---

# On‑tag UI
{: .no_toc }

1. TOC
{:toc}

![Six e-paper screen states](assets/img/tag-screens.svg)

## Principles

1. **The grade wins.** The setter grade is the biggest thing on the tag, readable from the mat. Community data is secondary and smaller.
2. **One press to start, one press to finish.** No menus on the tag. Anything complex lives in the setter app.
3. **Start from the setter's grade.** ✓ opens a vote at the setter grade, so "agree" is ✓ ✓. ▲/▼ opens it one grade harder or softer, so most votes take two presses.
4. **Feedback within 0.5 s.** Use partial refresh for vote screens. Do a full refresh at night to clear ghosting.
5. **Fail quiet.** If a press is ignored (cooldown, battery), say why on screen instead of doing nothing.

## Orientation

The tag snaps on magnetically at any of four 90° positions (D‑13). An accelerometer reads gravity when the tag is placed and turns the screen to match.

- **Four buttons, one at the middle of each screen edge** (D‑16). Whatever way the tag lands, there is one button on each side. The firmware gives them roles by position, not by part number: **left = ▼, right = ▲, top or bottom = ✓**.
- **Why four buttons when voting needs three:** a vote uses ▼, ✓ and ▲, but the tag can land at any of 4 rotations. A button at every edge means the voting layout looks the same whichever way it lands, and the screen labels the 3 in use. The spare (top or bottom) also takes ✓, and is free for info or setter functions later.
- **Soft labels.** Button symbols are drawn on the screen edge next to each button, so they always read correctly. The caps carry only a plain contrast‑colour dot (D‑16), since a printed ▲ would be wrong at 3 of the 4 mount rotations.
- **When it re‑reads:** on a motion wake (tag placed, moved or knocked), after the tag has been still for 1 s. A hysteresis band stops it flipping when the wall is steep or overhanging: on a roof the gravity vector is mostly into the panel, so it uses the in‑plane component and keeps the last rotation if that is too small.
- **Bonus signals:** "removed from base" (big motion + magnet off, could add a Hall sensor), "knocked" events for the setter app, and tap‑to‑wake.

{: .guess }
The 1 s settle time and the overhang threshold (keep the last rotation if the in‑plane gravity is under ~0.3 g) are first guesses to tune on the prototype.

### Install mode: level the base (firmware note)

The screen can only turn in 90° steps, so it is only square if the **base** is square. The detents fix the tag to the base, so a base screwed on 8° crooked gives a tag that sits 8° crooked at every rotation, and no screen rotation can fix that (Aaron, 12/10). Finer detents don't fix it either: with 24 positions a tag can still be 7.5° off. So the base gets levelled once, at install, using the tag's own accelerometer:

1. Drive the base screw until it is snug but the base still turns by hand (one centred screw, so it always can). Point the notch on the base lip roughly up.
2. Snap a tag on and enter install mode: **hold ▲ + ▼ for 3 s**, or tap **Level base** in the setter app.
3. The tag shows the live tilt: a large signed angle (`+3.5°`), a bubble‑level bar, and an arrow saying which way to turn the base. It reads **LEVEL ✓** inside ±1°.
4. Turn the base until it reads LEVEL, tighten the screw, and check it still reads LEVEL. Press ✓ (or wait 60 s) to leave.

Firmware:

- Angle = `atan2` of the in‑plane gravity components, taken modulo 90° to the nearest detent step, so any of the 4 tag rotations works. Low‑pass the samples (about 0.5 s) and refresh with partial updates about twice a second; install mode is short, so the power cost doesn't matter.
- Ignore the reading and say "too flat to level" when the in‑plane gravity is under ~0.3 g (roofs), the same threshold as the orientation logic above.
- Each tag stores a mounting offset (the accelerometer is never perfectly square on the PCB, or the PCB in the shell): measured once at assembly by placing the tag face up on a jig edge or a known‑level base, and saved in NVS.
- Outside install mode, report the tilt in the advert or a GATT read, so the setter app can flag a base that has slipped ("Base 6° off, re‑level").

{: .guess }
The ±1° band, the 3 s ▲ + ▼ hold and the mounting‑offset calibration step are first guesses. A one‑screw base may creep when the screw is torqued; if it does, a second short screw or a dab of double‑sided tape under the base holds it (see [Mechanical](mechanical.html)).

## Button map

Roles below are by position after orientation (see above). A tap counts when the button is let go, so a hold never casts a vote on the way.

| Input | Live | Voting | Idle / Unassigned |
|---|---|---|---|
| ▲ / ▼ | Start vote at setter grade ±1 | Change grade | – |
| ✓ | Start vote at setter grade | Submit vote | – |
| Hold ✓ 2 s | Show pairing QR (60 s) | – | Show pairing QR |
| Hold ✓ 5 s (Could) | Log ascent ("I sent it") | – | – |
| Hold ✓ + ▲ 10 s | Factory reset request (needs power cycle to confirm) | | |
| Hold ▲ + ▼ 3 s | [Install mode](#install-mode-level-the-base-firmware-note): live tilt to level the base | – | Install mode |
| Hold ✓ + ▼ 5 s | [Ship mode](power.html#onoff-and-ship-mode): show "Off", deep sleep | – | Ship mode |
| Hold any button 2 s (in ship mode) | Wake, back to last state | | |
| No input 5 s | – | Cancel, back to Live | – |

## Abuse handling

Votes on a shared device can't be tied to a person, so the goal is "good enough", not perfect.

- **Short cooldown:** after a vote, the tag ignores new votes for 10 s. That's long enough to stop mashing but short enough for a group to vote one after another. Configurable from the app.
- **Loose burst cap:** at most 120 votes per hour per tag by default, only to stop runaway spam. A busy gym can raise it from the app.
- **Burst flagging instead of hard limits:** most spam protection happens later, in the setter app, which flags runs of identical votes close together. That way real traffic on a busy night is never blocked at the wall.
- **Robust statistics:** show the median, not the mean; the app can also show a trimmed mean.
- **Min votes:** hide the community figure until 5 votes are in ("Community: need 5 votes").
- **Setter reset:** setters can clear votes from the app, e.g. after a hold spins and changes the problem.

{: .question }
Are 10 s and 120 per hour right for this gym? Tune them from pilot data. A busy problem at peak time might see a vote every minute or two.

## Grade scales

The app writes a scale table to the tag (up to 16 labels). Examples:

- V‑scale: `VB V0 V1 … V10`
- Font: `4 5 5+ 6A 6A+ … 7C`
- Circuit: `Yellow Green Blue Red Black` with each colour covering a range

The histogram always shows the setter grade ±3 steps, clipped to the scale.

## Screen layout rules (for the renderer)

- 200 × 200 px, 1‑bit. Two fonts: a heavy one for grades (digits 70 px high, stepping down to 46 or 28 px for long labels) and a small one for text. 70 px is about 9.5 mm on the 1.54" panel, **short of the 14 mm in F‑1**: at 14 mm even "V5" is wider than the screen, and 70 px is the most that fits "V10". Judge it from the mat on the first board (Q‑11).
- Top line: colour name + wall zone (left), setter initials + date (right).
- Grade block: centred, takes the top ~55% of the screen.
- Community line: "Community V4.5" (12 px bold) + "23 votes" (10 px, right‑aligned) on one 200 px line. Fits up to "Community V10.5 · 99 votes" with a 5 px gap; from 100 votes show just the number ("123").
- Histogram: 6–7 bars, dashed marker at the setter grade.
- Status bar (inverted) only when something needs attention: low battery, drift alert.
- Pairing QR screen: QR centred and as large as possible (≥ 140 px), tag ID in text under it, countdown bar.

## Accessibility

- The colour name is always written in text, so colour‑blind climbers don't depend on the bezel ring.
- High contrast black on white; no grey text smaller than 12 px.
- Buttons sit at the four edge midpoints, so you find them by touch; their roles are drawn on the screen beside them, and the caps carry only a plain dot (D‑16).
