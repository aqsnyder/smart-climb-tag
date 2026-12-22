---
title: Decisions
nav_order: 12
---

# Decision log

Short ADR‑style entries. Status is **Proposed** until Aaron confirms it. When a decision changes, add a new entry that supersedes the old one rather than editing history.

| ID | Decision | Status | Reason | Alternatives |
|---|---|---|---|---|
| D‑1 | E‑paper display, 1.54" B/W with partial refresh for the prototype | Proposed | Zero hold power, readable, cheap | TFT/OLED (power), colour e‑paper (slow) |
| D‑2 | ~~Two‑piece mount: screwed base with steel plates + tag with magnets and bayonet twist lock~~ | Superseded by D‑13 | One screw, cheap bases, survives kicks | Magnets only, adhesive, hook |
| D‑3 | Primary CR2450 coin cell with twist door, no charging | Proposed | ~3–4 year estimate, zero charging labour | LiPo + pogo dock, Qi, USB‑C |
| D‑4 | Voting on the tag with ▼ ✓ ▲; phone voting later | Proposed | Phones are not on the mat (assumption Q‑6) | Phone‑only via QR/NFC |
| D‑5 | Community figure = median, half‑grade resolution, hidden until 5 votes | Proposed | Robust to joke votes | Mean, trimmed mean |
| D‑6 | One smart tag per problem + passive start chips | Proposed | Start holds need a marker, not data | Smart pairs |
| D‑7 | Nordic nRF + nRF Connect SDK (Zephyr) + MCUboot | Proposed | Aaron's existing stack, good low power, DFU | ESP32 (power), TI CC26xx |
| D‑8 | Pre‑certified BLE module for v1 | Proposed | Modular approval keeps certification cheap | Chip‑down |
| D‑9 | App‑level HMAC‑signed writes with a per‑gym key, open reads | Proposed | Many tags × many phones; no bonding | LESC bonding per phone |
| D‑10 | Flutter setter app, offline first | Proposed | One codebase, BLE plugin, no Web Bluetooth on iOS | React Native, native ×2 |
| D‑11 | Store a vote histogram on the tag, not individual votes | Proposed | Simple, private, low flash wear | Vote log |
| D‑12 | Colour shown with a snap‑in bezel ring + colour name on screen | Proposed | Cheap, fast refresh, accessible | Colour e‑paper |
| D‑13 | Magnet‑only snap mount (magnet layout superseded by D‑16: discs, not rings): steel ring in a cupped base, ring magnet in the tag, accelerometer rotates the screen and button roles in 90° steps; 4 corner buttons (buttons moved by D‑16) | Proposed (Aaron, 12/08) | No twist or alignment for setters; lip takes side loads | D‑2 bayonet, free rotation with arbitrary‑angle rendering |
| D‑14 | Setters pair by scanning a QR the tag shows on its e‑paper (hold ✓ 2 s); one‑time nonce doubles as proof of presence for claiming | Proposed (Aaron, 12/08) | No hunting among many nearby tags; free, no NFC hardware | RSSI list only, NFC tap, printed QR sticker |
| D‑15 | Climbers find routes by searching the climber app off the mat; no QR/NFC on the tag for climbers | Proposed (Aaron, 12/08) | Keep phones off the mat | Bezel QR/NFC, BLE "near me" list |
| D‑16 | Buttons move from the screen corners to the edge midpoints (N/E/S/W, r = 25.5 mm) over 5 mm metal snap domes on the PCB, pushed by TPU caps with a plunger; 3 M2 shell screws at 45/165/285° on r = 28.5 mm (was 4; Aaron 12/09), PCB clamped by shell pads and posts and located by 2 pins, never threaded into; the shell screws pass through Ø2.5 clearance holes and clamp it boss‑to‑post (V12); coin cell on spring contacts, no SMD holder (Aaron 12/09); 4 Ø10 × 3 mm disc magnets (tag) and 4 Ø10 × 3 mm **steel** discs (base; magnets only if the pull test is weak, Aaron 12/09) replace the ring magnet and steel ring, at r = 20.5 mm; bezel ring snaps on with a 0.3 mm bead into a groove in the front‑shell step; button caps carry a neutral contrast dot, not symbols (Aaron, 12/09) | Proposed (12/09) | Corner buttons collided with the e‑paper module corners; domes give a crisp click and spring the cap back; a glued or press‑fit bezel could fall off, a snap bead holds and still pries off with a fingernail for colour swaps | Corner buttons on a bigger tag, SMD tact switches, glued bezel |
| D‑17 | No power switch; ship mode (hold ✓ + ▼ 5 s) shows "Off" and enters System OFF, a 2 s hold on any button wakes; battery pull‑tab for first power‑up | Proposed (Aaron, 12/10) | Sleep current is already a few µA; a switch adds a chalk path and a step setters forget | Slide switch, magnetic reed switch |
| D‑18 | BLE module: Raytac AN54LV‑15 (nRF54L15, chip antenna, 8.4 × 6.4 × 1.5 mm) on the board's top side at the edge, antenna outward; firmware targets the nRF54L15‑DK | Accepted (Aaron, 12/10) | Only candidate that fits the 1.6 mm top‑side height limit with a full certification list (FCC, IC, CE, MIC, …); antenna stays clear of the coin cell, magnets and steel discs; nRF54L15 sleeps and transmits on less current than nRF52840 | Raytac MDBT50Q‑1MV2 nRF52840 (2.05 mm tall, would sit on the bottom with the antenna facing the back shell); KAGA ES4L15BA1 (8.55 × 3.25 × 1.0 mm, newer and harder to source and hand‑solder) |
| D‑19 | BLE protocol v1 details ([contract](ble-protocol.html#the-contract)). Refines D‑9 and D‑14: the QR carries the tag ID and a 16‑byte one‑time secret and no BLE address; the secret signs `CLAIM` and wraps the gym key; a claimed tag takes gym‑key writes without a QR; signatures cover the tag ID and the target characteristic | Proposed (12/22) | iOS hides BLE addresses from apps; the first draft sent the gym key in clear during `CLAIM`; reset night needs writes without scanning every tag | BLE address in the QR, gym key in clear, LESC with passkey |
| D‑20 | Setter app details, refines D‑10: BLE plugin `universal_ble` instead of `flutter_blue_plus`; history kept as JSON in app storage and the gym key in the phone's keystore, no database yet | Proposed | `flutter_blue_plus` now needs a paid licence for any for‑profit use and its licence allows build‑time telemetry; `universal_ble` is BSD‑3. The plugin sits behind one small interface, so it is easy to swap. A pilot has tens of tags, which JSON handles | `flutter_blue_plus` with a licence, `flutter_reactive_ble`; Drift/SQLite (when sync or stats need queries) |
