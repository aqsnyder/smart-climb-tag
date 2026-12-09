---
title: Concept & journeys
nav_order: 3
---

# Concept & user journeys
{: .no_toc }

1. TOC
{:toc}

## Who touches the tag

| Person | Goal | Where they interact |
|---|---|---|
| **Route setter** | Label a new problem fast, see if the grade landed | Setter app (BLE), tag buttons for "identify" |
| **Head setter** | Plan resets, check grading consistency across the team | Setter app: history and stats |
| **Climber** | See the grade, argue with it, feel heard | Tag screen and buttons on the wall; climber app off the mat (search by name, colour, grade, zone) |
| **Front desk / owner** | Know what is on the wall, show off "community grades" | Optional gateway + dashboard (later phase) |

## The route lifecycle

A tag lives through many problems. Gyms reset sections every few weeks, so the design centres on that loop.

```mermaid
flowchart LR
    A[New tag<br/>unclaimed] -->|Setter app: claim to gym| B[Idle<br/>shows gym logo]
    B -->|Assign route:<br/>grade, colour, setter| C[Live<br/>collecting votes]
    C -->|Setter edits grade| C
    C -->|Strip: app retires route,<br/>votes archived| B
    B -->|Move base or tag<br/>to new problem| C
    C -.->|Low battery flag| D[Swap coin cell<br/>at desk]
    D -.-> C
```

## Journey 1: setting a new problem

1. Setter screws holds, and screws a **tag base** next to the start holds (or reuses a base already on the panel).
2. Snaps a tag onto the base (magnet, any rotation; the screen turns itself upright). The tag shows "Unassigned · hold ✓ for QR".
3. Holds ✓ on the tag for 2 s; the screen shows a pairing QR. Taps **Scan tag** in the setter app and points the camera at it. The app connects to exactly that tag, however many tags are nearby.
4. Picks grade (V‑scale or the gym's own circuit), hold colour, wall zone, setter name. Taps **Write**.
5. The tag refreshes: big grade, colour name, setter initials, date. Done in under 30 s.
6. Optional: sticks **start chips** next to the start holds (see [Mechanical](mechanical.html#start-markers)).

## Journey 2: climber votes

1. Climber reads "V4 · setter" and "community V4.6 · 23 votes".
2. After sending (or failing), presses ▲ or ▼. The screen shows "Your grade: V5" with the setter grade as the starting point.
3. Presses ✓ to submit, or waits 5 s and it cancels. The screen updates the histogram and says "Thanks".
4. The tag rate‑limits votes (see [On‑tag UI](tag-ui.html#abuse-handling)).

## Journey 3: reset night

1. Head setter opens **Reset** in the app and selects the zone being stripped.
2. The app walks the setter through each tag in the zone: retire route, archive votes, tag goes to Idle.
3. Tags either stay on the wall for the new set or come off into a bin. Batteries that report low are flagged in the list.

## Why not just a QR code and an app?

Several climbing apps already put a QR code on each route so climbers can log and grade on their phones. That works for loggers, but most climbers do not carry a phone on the mat, and the grade on the wall stays a single opinion. The point of this tag is that the **community grade is visible on the wall** and voting takes one press. Climbers who want to log or look up routes use the climber app off the mat, finding problems by name, colour, grade or zone. On purpose, nothing on the tag invites climbers to get their phones out at the wall (D‑15).

{: .guess }
The claim that "most climbers do not carry a phone on the mat" is an assumption to check with the gym (see [Open questions](open-questions.html)).

## Optional extras worth keeping in mind

- **"I sent it" counter**: long‑press ✓ logs an ascent. Gives setters a popularity signal.
- **Grade drift alert**: the app flags problems where the community median is more than one grade off after N votes.
- **Setter stats**: average signed difference between setter grade and community median, per setter, over months.
- **Comp mode**: the tag shows problem number and points instead of grade.
- **Colour bezel ring**: snap‑in coloured ring that matches the hold colour (the "ring" in "ring tag").
