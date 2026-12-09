---
title: Overview
nav_order: 1
---

# Smart Climb Tag
{: .fs-9 }

A route tag for bouldering gyms that shows **the setter's grade** and **what climbers think it is**, on a low‑power e‑paper screen, snapped onto a base that is screwed to the wall like any other hold.
{: .fs-6 .fw-300 }

By Aaron Snyder ([@aqsnyder](https://github.com/aqsnyder)), with help from Claude Code.
{: .text-grey-dk-000 }

![Concept render: the tag on its base on a plywood wall](assets/renders/hero-wall-v3.jpg)

## The idea in one paragraph

Gyms label problems with a plastic tag or a strip of tape that carries a V grade. That grade is one setter's opinion, and climbers argue about it at the mat all day. The Smart Climb Tag replaces the plastic tag with a ~70 mm round puck. Its e‑paper screen shows the setter grade in big type and, under it, the community average and a little histogram of votes. Climbers vote with three chunky buttons on the tag itself (no phone needed, since phones live in bags at the gym). Setters program, reset and read the tags from a BLE app on their phone. The tag snaps magnetically into a base that is screwed to the wall with one countersunk screw, so moving a tag at reset is a pull and a push.

## What makes setters want it

| Setter pain today | What the tag does |
|---|---|
| Printing/writing tags every reset | Pick grade, colour and setter name in the app, tap the tag, done |
| Tags fall off, get kicked, look tatty | Low‑profile puck, recessed screen, magnet snap‑on base, screen self‑orients |
| No feedback on grading except complaints | Live vote histogram per problem, and per‑setter "sandbag index" over time |
| Hard to know what is on the wall | Every tag advertises its route over BLE; the app builds a wall inventory just by walking past |
| Charging gadgets is a chore | Coin cell, multi‑year life estimate, battery swap in seconds (see [Power](power.html)) |

## Where to go next

- [Product renders](renders.html): concept renders from every angle
- [Concept & user journeys](concept.html): who uses it and how
- [Requirements](requirements.html): numbered, testable requirements
- [Mechanical & mounting](mechanical.html): two‑piece wall mount, magnets, start markers
- [Electronics & power](power.html): display, MCU, battery budget, charging options
- [Firmware & BLE protocol](ble-protocol.html): GATT, advertising, security
- [On‑tag UI](tag-ui.html) and [Phone app UX](app-ux.html): mockups
- [Cost targets](cost.html), [Open questions](open-questions.html), [Decisions](decisions.html), [Roadmap](roadmap.html)

{: .guess }
Anything marked like this is an estimate or an educated guess, not a verified number. Prices, current draws and dimensions in particular need checking against datasheets and quotes before they drive a design.

## Status

Planning only. No PCB, firmware or app code exists yet. The [Roadmap](roadmap.html) lists the first concrete tasks, and `CLAUDE.md` at the root of the repo is the handoff for a coding session.
