---
title: Decisions
nav_order: 11
---

# Decision log

Short ADR‑style entries. Status is **Proposed** until Aaron confirms it. When a decision changes, add a new entry that supersedes the old one rather than editing history.

| ID | Decision | Status | Reason | Alternatives |
|---|---|---|---|---|
| D‑1 | E‑paper display, 1.54" B/W with partial refresh for the prototype | Proposed | Zero hold power, readable, cheap | TFT/OLED (power), colour e‑paper (slow) |
| D‑2 | Two‑piece mount: screwed base with steel plates + tag with magnets and bayonet twist lock | Proposed | One screw, cheap bases, survives kicks | Magnets only, adhesive, hook |
| D‑3 | Primary CR2450 coin cell with twist door, no charging | Proposed | ~3–4 year estimate, zero charging labour | LiPo + pogo dock, Qi, USB‑C |
| D‑4 | Voting on the tag with ▼ ✓ ▲; phone voting later | Proposed | Phones are not on the mat (assumption Q‑6) | Phone‑only via QR/NFC |
| D‑5 | Crowd figure = median, half‑grade resolution, hidden until 5 votes | Proposed | Robust to joke votes | Mean, trimmed mean |
| D‑6 | One smart tag per problem + passive start chips | Proposed | Start holds need a marker, not data | Smart pairs |
| D‑7 | Nordic nRF + nRF Connect SDK (Zephyr) + MCUboot | Proposed | Aaron's existing stack, good low power, DFU | ESP32 (power), TI CC26xx |
| D‑8 | Pre‑certified BLE module for v1 | Proposed | Modular approval keeps certification cheap | Chip‑down |
| D‑9 | App‑level HMAC‑signed writes with a per‑gym key, open reads | Proposed | Many tags × many phones; no bonding | LESC bonding per phone |
| D‑10 | Flutter setter app, offline first | Proposed | One codebase, BLE plugin, no Web Bluetooth on iOS | React Native, native ×2 |
| D‑11 | Store a vote histogram on the tag, not individual votes | Proposed | Simple, private, low flash wear | Vote log |
| D‑12 | Colour shown with a snap‑in bezel ring + colour name on screen | Proposed | Cheap, fast refresh, accessible | Colour e‑paper |
