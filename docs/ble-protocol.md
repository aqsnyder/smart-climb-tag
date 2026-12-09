---
title: Firmware & BLE protocol
nav_order: 7
---

# Firmware & BLE protocol (draft v0)
{: .no_toc }

1. TOC
{:toc}

## System view

```mermaid
flowchart LR
    subgraph Wall
      T1[Tag] & T2[Tag] & T3[Tag]
    end
    S[Setter app<br/>Flutter, iOS + Android] <-- BLE GATT, signed writes --> T1
    S -. passive scan of adverts .-> T2 & T3
    C[Climber] -- buttons --> T1
    S <-. optional sync .-> CL[(Cloud DB<br/>phase 3)]
    G[Front‑desk gateway<br/>nRF/ESP32 scanner, phase 3] -. scans adverts .-> T1 & T2 & T3
    G -.-> CL
    CL -.-> D[Gym dashboard / route page]
```

The tag is the source of truth for its live route and votes. The app keeps a history copy. Nothing in v1 needs the internet.

## Firmware stack

- nRF Connect SDK (Zephyr), MCUboot + MCUmgr SMP for OTA DFU (F‑12).
- Settings/NVS in flash for route data and vote histogram (F‑8).
- Accelerometer: read gravity on motion wake (tag placed/moved), pick the nearest 90° rotation, then sleep the sensor's data path; motion interrupt also flags `removed`/`knocked` events.
- Button handling via GPIO interrupts with debounce; system OFF or deep idle otherwise.
- Display driver: Zephyr's SSD16xx driver or a thin custom driver; render with a tiny font set (one large grade font, one small text font) to keep flash small.

### Tag state machine

```mermaid
stateDiagram-v2
    [*] --> Unclaimed
    Unclaimed --> Idle: claim (gym key written)
    Idle --> Live: assign route
    Live --> Voting: ▲ or ▼
    Voting --> Live: ✓ submit / 5 s timeout
    Live --> Live: setter edits route
    Live --> Idle: retire route
    Idle --> Unclaimed: factory reset (signed)
    Live --> PairingQR: hold ✓ 2 s
    Idle --> PairingQR: hold ✓ 2 s
    Unclaimed --> PairingQR: hold ✓ 2 s
    PairingQR --> Live: app connects + signed write / 60 s timeout
```

## Advertising payload

Manufacturer Specific Data so the app can show a full wall inventory without connecting (F‑11). Use 0xFFFF as company ID in development; a real Bluetooth SIG company ID is needed before selling.

| Bytes | Field | Notes |
|---|---|---|
| 2 | Company ID | 0xFFFF during development |
| 1 | Protocol version | 0x01 |
| 4 | Tag ID | Derived from FICR device ID |
| 2 | Gym ID hash | Lets the app ignore other gyms' tags |
| 2 | Route ID | 0 = no route |
| 1 | Setter grade | Index into the grade scale |
| 1 | Community median ×2 | Half‑grade resolution |
| 2 | Vote count | |
| 1 | Battery % | |
| 1 | Flags | bit0 pairing, bit1 low batt, bit2 drift alert, bit3 unclaimed |
| **17** | | Fits in the 31‑byte legacy advert with a short name |

## GATT service (custom 128‑bit UUIDs, TBD)

| Characteristic | Props | Content |
|---|---|---|
| Nonce | Read | 8‑byte random challenge, refreshed after each signed write |
| Route | Read, Write (signed) | Route ID, grade scale ID, setter grade, colour, zone, setter initials, set date, flags |
| Votes | Read, Notify | Histogram (up to 16 bins × uint16), total, ascents |
| Command | Write (signed) | `IDENTIFY`, `RETIRE`, `CLEAR_VOTES`, `SET_TIME`, `SET_SCHEDULE`, `CLAIM`, `FACTORY_RESET` |
| Grade scale | Read, Write (signed) | Labels for up to 16 grades (e.g. "VB", "V0" … or "Yellow 1–3") |
| Battery Service, Device Info | Standard SIG services | |
| SMP (MCUmgr) | Standard | DFU, signed images only |

## Security model

{: .decision }
App‑level signed writes instead of BLE bonding. Each gym has a 128‑bit **gym key**, written to a tag once during `CLAIM`. Every write carries `HMAC‑SHA256(gym_key, nonce ‖ payload)` truncated to 8 bytes. Any setter phone that holds the gym key can manage any tag without pairing each phone to each tag.

- Bonding is awkward with dozens of tags and several setter phones, and iOS bonding UX is clunky.
- **Pairing by QR (D‑14):** holding ✓ for 2 s shows a QR code on the e‑paper. It encodes `sct:1/<tag ID>/<BLE address>/<pairing nonce>`. The setter app scans it, connects straight to that address, and must include the nonce in its first signed write. The nonce is random per QR display and expires after 60 s or one use.
- Claiming an unclaimed tag requires a valid pairing nonce, which proves the setter is physically at the tag. A photo of an old QR is useless once it expires.
- QR size: version 3 (29×29 modules) at 5 px/module = 145 px, fits the 200 px screen with a quiet zone (guess: check the payload length once the format is fixed).
- Factory reset requires either a signed command or a long hold (10 s ✓ + ▲) plus a power cycle, so a lost gym key does not brick a fleet.
- Reads are open: grades are public information anyway.
- Firmware images signed with MCUboot keys; DFU only accepted with a signed `DFU_ENABLE` command first.

## Vote handling on the tag

- Store a histogram, not individual votes (privacy, flash wear, simplicity).
- Community figure: show **median** with half‑grade resolution; the trimmed mean also works. A median shrugs off the friend who votes V10 as a joke.
- See [On‑tag UI → abuse handling](tag-ui.html#abuse-handling) for rate limits.
- Flash wear: write the histogram at most once every 5 minutes, or at retire, or on low battery (RAM copy in between). NVS spreads wear across pages. Trade‑off: up to 5 minutes of votes are lost if the cell is pulled without warning; fine for this use (F‑8 covers deliberate battery swaps, which go through the app's retire/swap flow).
