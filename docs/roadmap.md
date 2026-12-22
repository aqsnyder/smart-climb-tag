---
title: Roadmap
nav_order: 13
---

# Roadmap
{: .no_toc }

Each task has a done‑when line so a coding session can pick it up and know when to stop. Phases overlap; 1A, 1B and 1C can run in parallel.

1. TOC
{:toc}

## Phase 0: validate with the gym (no code, ~1 week)

- [ ] Talk to 2–3 setters with the [open questions](open-questions.html) Q‑1 to Q‑10. **Done when** answers are logged in [Decisions](decisions.html).
- [ ] Print the [screen mockups](tag-ui.html) at 1:1, tape them next to a problem, check legibility from the mat (Q‑11).
- [ ] Print 5 base + dummy tag shells, let setters mount and pull them.

## Phase 1A: firmware on a dev kit

Hardware: nRF54L15‑DK (the board's module is an nRF54L15, D‑18) + Waveshare/GoodDisplay 1.54" 200×200 e‑paper breakout + 3 buttons on a breadboard.

- [x] `firmware/` NCS app skeleton: builds for the DK board, west manifest pinned. **Done when** `west build -b nrf54l15dk/nrf54l15/cpuapp` succeeds in CI.
- [ ] E‑paper driver + renderer for screens 1–6. **Done when** all six screens render and partial refresh is < 0.6 s. *Written 12/22, screens checked on a PC; panel timing waits for hardware.*
- [x] Pairing QR screen (QR encoder, e.g. a small C QR library) with one‑time nonce.
- [ ] Accelerometer orientation (90° screen steps) and [install mode](tag-ui.html#install-mode-level-the-base-firmware-note) with a live tilt reading for levelling the base. **Done when** the tag shows the base angle to within ±1° of a digital level at all 4 rotations. *Written 12/22, not yet run on a board.*
- [x] Button state machine per [BLE protocol](ble-protocol.html#tag-state-machine), with cooldown. **Done when** unit tests (ztest, native_sim) cover the state machine.
- [ ] Advertising payload per spec. **Done when** nRF Connect mobile decodes the fields as expected. *Written 12/22, not yet run on a board.*
- [ ] GATT service with HMAC‑signed writes. **Done when** a Python `bleak` test script can claim, assign, read votes, retire, and a bad signature is rejected. *Written 12/22 with the script, `tools/tagtool.py`; not yet run on a board.*
- [ ] NVS persistence + MCUboot/SMP DFU. **Done when** votes survive a reset and a signed image updates over BLE. *Written 12/22 (ZMS, the nRF54L replacement for NVS); not yet run on a board.*
- [ ] Power measurement with PPK2. **Done when** the [power budget](power.html#power-budget-estimate) table has measured numbers.

## Phase 1B: setter app MVP

Written and tested against simulated tags. The boxes get ticked on real tags, with the [bring‑up test](https://github.com/aqsnyder/smart-climb-tag/blob/main/app/README.md#bring-up-test-with-a-real-tag).

- [ ] `app/` Flutter project, `universal_ble` (D‑20). **Done when** it builds for iOS and Android.
- [ ] Scan‑tag flow: camera QR scan → connect to that address → nonce in first signed write. **Done when** pairing works with 5+ tags powered nearby.
- [ ] Nearby list from adverts, sorted by RSSI (fallback + inventory). **Done when** a dev‑kit tag shows up with decoded fields.
- [ ] Claim + assign + retire flows with HMAC signing, shared test vectors with the firmware.
- [ ] Gym settings: grade scales, colours, zones, setters, gym key QR export.
- [ ] Reset night batch flow + CSV export.

## Phase 1C: mechanical

- [x] `mechanical/` CadQuery models for base, tag shells, battery door, bezel ring, TPU buttons, start chips. **Done when** STEP + STL export from one script.
- [ ] Print in PETG/ASA, iterate lip height, magnet size and detents. **Done when** setters say it is easy to mount and it passes the kick test.

## Phase 2: custom PCB and pilot (5 → 30 tags)

- [x] `hw/tag-board/` KiCad 10 project from kicad-project-template; outline, holes and keep‑outs applied from the Onshape interface (`mechanical/ecad/`).
- [ ] Schematic around the Raytac AN54LV‑15 (D‑18), parts imported with 3D models. **Done when** ERC is clean and Aaron has reviewed it.
- [ ] Placement and routing per [PCB notes](power.html#pcb-notes-for-the-kicad-session). **Done when** DRC is clean and the board STEP passes the Onshape interference check.
- [ ] Rev A: 10 boards assembled (JLCPCB or similar), bring‑up checklist, current measurement.
- [ ] Pilot: 5 tags for one reset cycle, then 30 tags across a zone. Collect votes, battery drop, breakages, setter feedback.
- [ ] Rev B fixes.

## Phase 3: connected features (optional)

- [ ] Gateway: nRF or ESP32 scanner at the front desk, posting adverts to a small backend.
- [ ] Backend (Supabase or similar) for multi‑setter sync and history.
- [ ] Climber app/web: search routes by name, colour, grade, zone; merge app votes with tag votes.
- [ ] Dashboard: wall map, grade distribution, drift alerts, setter stats.

## Phase 4: productise (only if selling)

- [ ] DFM review, injection mould tooling, colour rings.
- [ ] FCC/CE (modular approval), Bluetooth SIG listing, company ID.
- [ ] Packaging, setter quick‑start card, warranty and support plan.
