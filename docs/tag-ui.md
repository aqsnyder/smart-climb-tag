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

1. **The grade wins.** The setter grade is the biggest thing on the tag, readable from the mat. Crowd data is secondary and smaller.
2. **One press to start, one press to finish.** No menus on the tag. Anything complex lives in the setter app.
3. **Start from the setter's grade.** ✓ opens a vote at the setter grade, so "agree" is ✓ ✓. ▲/▼ opens it one grade harder or softer, so most votes take two presses.
4. **Feedback within 0.5 s.** Use partial refresh for vote screens. Do a full refresh at night to clear ghosting.
5. **Fail quiet.** If a press is ignored (cooldown, battery), say why on screen instead of doing nothing.

## Orientation

The tag snaps on magnetically at any of four 90° positions (D‑13). An accelerometer reads gravity when the tag is placed and turns the screen to match.

- **Four buttons, one at each corner of the screen.** Whatever way the tag lands, two buttons are at the bottom and two at the top. The firmware gives them roles by position, not by part number: **bottom‑left = ▼, bottom‑right = ▲, either top button = ✓**.
- **Soft labels.** Button symbols are drawn on the screen edge next to each button, so they always read correctly. The membrane itself has only plain round bumps.
- **When it re‑reads:** on a motion wake (tag placed, moved or knocked), after the tag has been still for 1 s. A hysteresis band stops it flipping when the wall is steep or overhanging: on a roof the gravity vector is mostly into the panel, so it uses the in‑plane component and keeps the last rotation if that is too small.
- **Bonus signals:** "removed from base" (big motion + magnet off, could add a Hall sensor), "knocked" events for the setter app, and tap‑to‑wake.

{: .guess }
The 1 s settle time and the overhang threshold (keep the last rotation if the in‑plane gravity is under ~0.3 g) are first guesses to tune on the prototype.

## Button map

Roles below are by position after orientation (see above).

| Input | Live | Voting | Idle / Unassigned |
|---|---|---|---|
| ▲ / ▼ | Start vote at setter grade ±1 | Change grade | – |
| ✓ | Start vote at setter grade | Submit vote | – |
| Hold ✓ 2 s | Show pairing QR (60 s) | – | Show pairing QR |
| Hold ✓ 5 s (Could) | Log ascent ("I sent it") | – | – |
| Hold ✓ + ▲ 10 s | Factory reset request (needs power cycle to confirm) | | |
| No input 5 s | – | Cancel, back to Live | – |

## Abuse handling

Votes on a shared device can't be tied to a person, so the goal is "good enough", not perfect.

- **Cooldown:** after a vote, the tag ignores new votes for 60 s (configurable from the app).
- **Burst cap:** at most N votes per hour per tag (default 30).
- **Robust statistics:** show the median, not the mean; the app can also show a trimmed mean.
- **Min votes:** hide the crowd figure until 5 votes are in ("Crowd: need 5 votes").
- **Setter reset:** setters can clear votes from the app, e.g. after a hold spins and changes the problem.

{: .question }
Is a 60 s cooldown annoying when two friends want to vote one after the other? Option: 15 s cooldown + burst cap. Test with real climbers.

## Grade scales

The app writes a scale table to the tag (up to 16 labels). Examples:

- V‑scale: `VB V0 V1 … V10`
- Font: `4 5 5+ 6A 6A+ … 7C`
- Circuit: `Yellow Green Blue Red Black` with each colour covering a range

The histogram always shows the setter grade ±3 steps, clipped to the scale.

## Screen layout rules (for the renderer)

- 200 × 200 px, 1‑bit. Two fonts: a 72 px heavy numeric font for grades, a 12 px font for text.
- Top line: colour name + wall zone (left), setter initials + date (right).
- Grade block: centred, takes the top ~55% of the screen.
- Crowd line: "Crowd V4.5" + vote count.
- Histogram: 6–7 bars, dashed marker at the setter grade.
- Status bar (inverted) only when something needs attention: low battery, drift alert.
- Pairing QR screen: QR centred and as large as possible (≥ 140 px), tag ID in text under it, countdown bar.

## Accessibility

- The colour name is always written in text, so colour‑blind climbers don't depend on the bezel ring.
- High contrast black on white; no grey text smaller than 12 px.
- Buttons have raised shapes (▲ ▼ ✓) you can find by touch.
