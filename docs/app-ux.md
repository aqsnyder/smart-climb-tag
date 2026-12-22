---
title: Phone app UX
nav_order: 9
---

# Phone app UX
{: .no_toc }

1. TOC
{:toc}

![Setter app mockups](assets/img/app-mockups.svg)

## Two audiences, two front ends

| | Setter app | Climber page |
|---|---|---|
| Who | Setters, head setter | Anyone with a phone |
| Platform | Native app (Flutter + `universal_ble`, D‑20) | Climber app or web page, used off the mat |
| Talks to | Tags over BLE (signed writes) | Cloud DB only (phase 3); never the tags directly |
| v1? | **Yes** | No, phase 3 |

{: .decision }
Flutter for the setter app: one codebase for iOS and Android, a mature BLE plugin, and good offline storage. React Native + `react-native-ble-plx` is a fine alternative if Aaron prefers TypeScript.

## Visual style

Dark theme by default: setters work under bright gym lights but often in caves and corners, and a dark UI keeps glare down and battery use low on OLED phones.

| Token | Value | Use |
|---|---|---|
| Background | `#0b0d10` → `#14171c` gradient | Screens |
| Surface | `#171a20` | Cards, rows |
| Text | `#f5f5f4` / `#8b93a1` | Primary / secondary |
| Accent | `#ff8a2a` → `#f05d0e` | One action per screen, community grade, progress (matches the tag's orange bezel) |
| Good / warn / bad | `#3ddc84` / `#fbbf24` / `#ff6b6d` | Battery, low battery, grade drift |
| Hold colours | Ring around the grade badge | Same colours as the bezel rings |

Rules: grades are set in a heavy display weight and are the biggest thing on every screen. Each screen has one orange primary action, and the orange scan button sits in thumb reach.

## Setter app screens

The first version is in [`app/`](https://github.com/aqsnyder/smart-climb-tag/tree/main/app) and covers 1 to 5. Differences from the mockups: Reset night has its own tab in place of Stats (6, not built), and Scan is the orange button on the Wall tab.

1. **Scan tag** (primary): a big button opens the camera; scanning the tag's pairing QR connects straight to it. **Nearby tags** (fallback and inventory): built from passive advert scans, sorted by signal strength. Badges: pairing, low battery, drift alert, unassigned. Doubles as a wall inventory.
2. **New problem / Edit**: grade chips (scale from gym settings), colour swatches, zone, setter (defaults to me), auto number and date. One big **Write to tag** button. The tag flashes its screen to confirm.
3. **Route detail**: setter vs community, histogram, ascents, votes over time. Actions: Edit, Clear votes, Retire.
4. **Reset night**: pick a zone; walk the wall; tags in range move to the top; tap to retire. Retiring archives the votes to the phone and resets the tag to Idle. Low battery tags are flagged so cells get swapped while tags are off the wall.
5. **Gym settings** (not drawn): grade scales, colours, zones, setter list, vote cooldown, open hours (advert schedule), gym key export/import via QR for adding a new setter phone.
6. **Stats** (not drawn, Should): per‑setter average difference between setter and community grade ("sandbag index"), grade distribution of the wall vs target distribution.

## Interaction details that matter on the gym floor

- **Big targets, one hand.** Setters hold a drill in the other hand.
- **Offline first.** Everything works with no signal. Sync is a later add‑on.
- **Scan, don't hunt.** Nobody should type or read a tag ID, or guess which of 20 nearby tags is the right one. Pairing is "hold ✓ on the tag" + "scan the QR" (D‑14).
- **Undo.** Retire gets a 10 s undo. It puts the problem back with no votes, because the tag has already forgotten them; the old votes stay in the phone's archive. Clear votes can't be undone on the tag, so it asks first.
- **Batch safety.** No "retire everything in range" without a confirm that names the count and zone.

## Sharing the gym key between setters

- The head setter's phone creates the gym key at first launch.
- Adding a setter: head setter shows a QR containing the gym key (encrypted with a short PIN), new setter scans it.
- Losing a phone: rotate the key from the app; the app re‑signs a `REKEY` to each tag on the next pass (tags accept a signed rekey from the old key). Not in the app yet.

{: .question }
Does the gym want multi‑setter sync (shared history across phones) in v1? If yes, a small hosted backend (Supabase or Firebase) comes in earlier. See [Open questions](open-questions.html).

## Climber app (phase 3)

{: .decision }
Climbers find a problem by **searching the app** (name, colour, grade, wall zone, setter), not by scanning or tapping the tag. Nothing on the tag invites phones onto the mat (D‑15).

- Built on the cloud DB, which the setter app fills when routes are assigned. Works away from the wall: browse before a session, log ascents and rate afterwards.
- App votes merge with tag votes in the cloud; the gateway or the next setter visit pushes merged numbers back to the tag.
- No BLE in the climber app, so no "near me" list and no reason to stand at the wall with a phone.
