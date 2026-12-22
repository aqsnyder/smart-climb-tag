---
title: Firmware & BLE protocol
nav_order: 7
---

# Firmware & BLE protocol (version 1)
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
- Zephyr settings on ZMS (the nRF54L15 has RRAM, not flash) for route data and vote histogram (F‑8).
- Accelerometer: read gravity on motion wake (tag placed/moved), pick the nearest 90° rotation, then sleep the sensor's data path; motion interrupt also flags `removed`/`knocked` events.
- Button handling via GPIO interrupts with debounce; system OFF or deep idle otherwise.
- Display driver: thin custom SSD1681 driver. The panel's rail is switched off between refreshes, so a partial refresh has to reload the previous image first; Zephyr's stock driver assumes the panel stays powered. Large grade font plus two small text fonts, 1‑bit.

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

## The contract

This page, [`tools/tagproto.py`](https://github.com/aqsnyder/smart-climb-tag/blob/main/tools/tagproto.py) (reference codec) and [`tools/vectors.json`](https://github.com/aqsnyder/smart-climb-tag/blob/main/tools/vectors.json) (test vectors) are one contract. Firmware and app are both tested against the vectors. To change the protocol: change all three plus the firmware and app code in one pull request, and raise the version byte if an old app would misread the new bytes.

- All integers are **little‑endian**. Text is UTF‑8, zero‑padded to a fixed size, with no terminator when full.
- The tag never needs bonding or pairing in the Bluetooth sense. Every characteristic can be read by anyone.
- Every write is a **write with response** in one ATT packet (no long writes). The longest is 170 bytes, so the app must have an ATT MTU of at least 173. iOS negotiates 185 or more by itself; Android has to ask.
- **Tag ID** is a 32‑bit number from the chip's factory ID. Write it as 8 uppercase hex digits. The screen shows the last 4 ("TAG 3F9A").

## Advertising

Legacy connectable advertising, every 2 s; every 100 ms while the pairing QR shows (*guess*, tune at bring‑up). No adverts during a connection, in ship mode, or outside open hours.

**Advert packet:** flags, then Manufacturer Specific Data (18 bytes, company ID first), so the app can show a full wall inventory without connecting (F‑11).

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 2 | Company ID | `0xFFFF` during development; a real Bluetooth SIG company ID is needed before selling |
| 2 | 1 | Protocol version | `0x01` |
| 3 | 4 | Tag ID | |
| 7 | 2 | Gym hash | First 2 bytes of HMAC‑SHA256(gym key, "gym‑id" in plain ASCII, `67796d2d6964`); 0 = unclaimed |
| 9 | 2 | Route ID | 0 = no route |
| 11 | 1 | Scale ID | `0xFF` = no route |
| 12 | 1 | Setter grade | Index into the scale; `0xFF` = no route |
| 13 | 1 | Community median × 2 | 11 = halfway between index 5 and 6; `0xFF` until the minimum number of votes is in (D‑5) |
| 14 | 2 | Vote count | |
| 16 | 1 | Battery % | |
| 17 | 1 | Flags | bit 0 pairing QR showing, 1 low battery, 2 drift (median a full grade or more from the setter), 3 unclaimed, 4 base tilted more than 5°, 5 firmware update open |

**Scan response:** the 128‑bit service UUID and the name `SCT-3F9A`.

Many phones, Windows and macOS hide or filter company ID `0xFFFF` data differently, so match on the service UUID first, then parse the manufacturer data.

## Pairing QR

Hold ✓ for 2 s. The tag shows a QR for 60 s with this text, all in the QR alphanumeric set (version 3 at error level M, 29 × 29 modules, 145 px at 5 px each):

```
SCT:1/<tag ID, 8 hex>/<secret, 32 hex>
SCT:1/12AB3F9A/A0A1A2A3A4A5A6A7A8A9AAABACADAEAF
```

- There is no BLE address in it: iOS never shows one to an app. The app scans for an advert with this tag ID and connects to that.
- The **secret** is 16 random bytes, new for each QR, dead after 60 s or after one successful `CLAIM`. It never goes over the air.
- On a claimed tag the QR only tells the app *which* tag this is. Writes are signed with the gym key as usual, so the app can also manage a tag from the nearby list without a QR.

## GATT service

UUIDs are `d9bdXXXX-9bb1-4bb4-b442-86f6ee48ead6`.

| XXXX | Characteristic | Props | Size | Content |
|---|---|---|---|---|
| `0001` | *(service)* | | | |
| `0002` | Challenge | Read, Notify | 9 | 8 random bytes, then the result of the last write on this connection (0 = OK, else an error code below) |
| `0003` | Route | Read, Write signed | 36 (+8) | Current route. A read with no route has route ID 0 |
| `0004` | Votes | Read, Notify | 40 | Histogram and totals |
| `0005` | Command | Write signed | 1–17 (+8) | Opcode, then arguments |
| `0006` | Scale | Read, Write signed | 162 (+8) | Grade labels |
| `0007` | Info | Read, Notify | 20 | Version, state, battery, tilt |

Standard services beside it: Battery, Device Information, and MCUmgr SMP for firmware update.

### Route

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 2 | Route ID | 1–65535, chosen by the app |
| 2 | 1 | Scale ID | Must match the scale stored on the tag, or `BAD_VALUE`; write Scale first |
| 3 | 1 | Setter grade | Index into the scale |
| 4 | 12 | Colour name | "ORANGE" |
| 16 | 12 | Zone | "CAVE" |
| 28 | 4 | Setter initials | "JR" |
| 32 | 3 | Set date | Year − 2000, month, day |
| 35 | 1 | Flags | bit 0: show the date as day/month. Others 0 |

- A **new route ID** starts a new route: votes go to zero.
- The **same route ID** is an edit: votes stay.
- Text wider than its place on the screen is cut there, not refused.

### Scale

Scale ID (1 byte, 0–254), label count (1 byte, 1–16), then 16 labels of 10 bytes each, unused ones all zero. Scale ID is the app's own number for the scale. Changing the scale while a route is live is allowed only with the same scale ID and at least as many labels as the live grade and every grade that has votes need (a label fix); otherwise `WRONG_STATE`.

### Votes

| Offset | Size | Field |
|---|---|---|
| 0 | 2 | Route ID |
| 2 | 1 | Scale ID |
| 3 | 1 | Setter grade |
| 4 | 2 | Total votes |
| 6 | 1 | Median × 2, `0xFF` with no votes (not hidden below the minimum here, unlike the advert) |
| 7 | 1 | 0 |
| 8 | 32 | 16 bins of 2 bytes, one per grade index |

Read it and store it **before** `RETIRE`: the tag forgets the votes.

### Info

| Offset | Size | Field |
|---|---|---|
| 0 | 1 | Protocol version (1) |
| 1 | 3 | Firmware version: major, minor, patch |
| 4 | 4 | Tag ID |
| 8 | 1 | State: 0 unclaimed, 1 idle, 2 live, 3 voting, 4 pairing QR, 5 levelling |
| 9 | 1 | Battery % |
| 10 | 2 | Battery mV |
| 12 | 2 | Base tilt, signed tenths of a degree, positive = turn the base anticlockwise to fix it; `0x7FFF` = unknown |
| 14 | 1 | Screen rotation, 0–3 quarter turns |
| 15 | 1 | Flags, as in the advert |
| 16 | 4 | Uptime, seconds |

### Commands

| Opcode | Command | Arguments | Allowed when |
|---|---|---|---|
| `01` | `IDENTIFY` | | Claimed. Flashes the screen |
| `02` | `RETIRE` | route ID (2) | Live. A different route ID gives `ROUTE_MISMATCH` |
| `03` | `CLEAR_VOTES` | route ID (2) | Live |
| `04` | `SET_TIME` | Unix time UTC (4), UTC offset in minutes (2, signed) | Claimed. Send on every connection: the clock is lost with the battery |
| `05` | `SET_CONFIG` | vote cooldown s (1), votes per hour cap (2), votes before the median shows (1), opens (2), closes (2) | Claimed. Opens/closes are minutes after local midnight; equal = always open |
| `06` | `CLAIM` | wrapped gym key (16) | Unclaimed and QR showing. **Signed with the QR secret** |
| `07` | `REKEY` | wrapped new gym key (16) | Claimed. Signed with the old key |
| `08` | `FACTORY_RESET` | | Claimed |
| `09` | `DFU_ENABLE` | | Claimed. Opens SMP for 10 minutes |
| `0A` | `SHIP_MODE` | | Claimed. Shows "Off" and powers down after disconnect |
| `0B` | `LEVEL_BASE` | | Claimed. Starts install mode; tilt is notified on Info |

### Error codes

A refused write returns one of these as the ATT error, and the same byte is the last byte of Challenge, because phone BLE libraries don't reliably pass ATT application errors through.

| Code | Name | Meaning |
|---|---|---|
| `00` | `OK` | |
| `80` | `BAD_LENGTH` | |
| `81` | `BAD_SIGNATURE` | Wrong key, stale challenge, or wrong tag |
| `82` | `WRONG_STATE` | Not allowed in this state (see the tables) |
| `83` | `NOT_PAIRING` | `CLAIM` without a QR showing |
| `84` | `BAD_VERSION` | Reserved |
| `85` | `BAD_VALUE` | A field is out of range |
| `86` | `ROUTE_MISMATCH` | The tag has a different route than the app thinks |
| `87` | `UNKNOWN_OPCODE` | |
| `88` | `STORAGE` | The tag could not save it |

## Security model

{: .decision }
App‑level signed writes instead of BLE bonding (D‑9, D‑19). Each gym has a 128‑bit **gym key**, given to a tag once during `CLAIM`. Any setter phone that holds the gym key can manage any tag without pairing each phone to each tag.

**Signature.** The last 8 bytes of every write:

```
HMAC-SHA256(key, "sct1" || challenge (8) || tag ID (4) || target (1) || payload)[0:8]
```

- `target` is `0x81` for Route, `0x82` for Scale, and the opcode for a command. The payload is everything before the signature, so for a command it includes the opcode.
- `key` is the gym key, except for `CLAIM`, which uses the QR secret.
- The **challenge** is new on every connection and after every signed write, accepted or refused. Read it again (or subscribe) before the next write. A recorded write is useless on any other tag, characteristic or connection.

**Handing over a key.** The gym key never goes over the air in clear:

```
CLAIM: gym key XOR HMAC-SHA256(QR secret,   "claim" || challenge)[0:16]
REKEY: new key XOR HMAC-SHA256(old gym key, "rekey" || challenge)[0:16]
```

- Claiming needs the QR secret, which proves the setter is standing at the tag. A photo of an old QR is useless once it expires. Someone who photographs the QR *while it shows* and records the radio at the same moment could learn the gym key; accepted for this product.
- Factory reset needs a signed command or a long hold (✓ + ▲ for 10 s) plus a power cycle, so a lost gym key does not brick a fleet.
- Reads are open: grades are public information anyway.
- Firmware images are signed with an MCUboot key, and the tag only accepts one after a signed `DFU_ENABLE`.

### Example session: assign a route

1. Scan, find the tag ID, connect, ask for MTU 247.
2. Read Info and check the version. Read Challenge.
3. Write `SET_TIME`. Read Challenge.
4. If the tag's Scale differs from the gym's, write Scale. Read Challenge.
5. Write Route. The screen redraws; that is the confirmation (S‑3).

## Vote handling on the tag

- Store a histogram, not individual votes (privacy, flash wear, simplicity).
- Community figure: show **median** with half‑grade resolution; the trimmed mean also works. A median shrugs off the friend who votes V10 as a joke.
- See [On‑tag UI → abuse handling](tag-ui.html#abuse-handling) for rate limits.
- Flash wear: write the histogram at most once every 5 minutes, or at retire, or on low battery (RAM copy in between). ZMS spreads wear. Trade‑off: up to 5 minutes of votes are lost if the cell is pulled without warning; fine for this use (F‑8 covers deliberate battery swaps, which go through the app's retire/swap flow).
