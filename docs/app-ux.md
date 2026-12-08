---
title: Phone app UX
nav_order: 8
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
| Platform | Native app (Flutter + `flutter_blue_plus`) | Web page opened by NFC tap or QR on the bezel |
| Talks to | Tags over BLE (signed writes) | Cloud DB only (phase 3); no BLE, because iOS Safari has no Web Bluetooth |
| v1? | **Yes** | No, phase 3 |

{: .decision }
Flutter for the setter app: one codebase for iOS and Android, a mature BLE plugin, and good offline storage (SQLite/Drift). React Native + `react-native-ble-plx` is a fine alternative if Aaron prefers TypeScript.

## Setter app screens

1. **Nearby tags**: built from passive advert scans, no connections. Sorted by signal strength, so the tag in front of you is on top. Badges: pairing, low battery, drift alert, unassigned. Doubles as a wall inventory.
2. **New problem / Edit**: grade chips (scale from gym settings), colour swatches, zone, setter (defaults to me), auto number and date. One big **Write to tag** button. The tag flashes its screen to confirm.
3. **Route detail**: setter vs crowd, histogram, ascents, votes over time. Actions: Edit, Clear votes, Retire.
4. **Reset night**: pick a zone; walk the wall; tags in range move to the top; tap to retire. Retiring archives the votes to the phone and resets the tag to Idle. Low battery tags are flagged so cells get swapped while tags are off the wall.
5. **Gym settings** (not drawn): grade scales, colours, zones, setter list, vote cooldown, open hours (advert schedule), gym key export/import via QR for adding a new setter phone.
6. **Stats** (not drawn, Should): per‑setter average difference between setter and crowd grade ("sandbag index"), grade distribution of the wall vs target distribution.

## Interaction details that matter on the gym floor

- **Big targets, one hand.** Setters hold a drill in the other hand.
- **Offline first.** Everything works with no signal. Sync is a later add‑on.
- **Proximity, not IDs.** Nobody should type or read a tag ID. Pairing is "hold ✓ on the tag" + "top of the list".
- **Undo.** Retire and Clear votes get a 10 s undo snackbar; archived data stays on the phone.
- **Batch safety.** No "retire everything in range" without a confirm that names the count and zone.

## Sharing the gym key between setters

- The head setter's phone creates the gym key at first launch.
- Adding a setter: head setter shows a QR containing the gym key (encrypted with a short PIN), new setter scans it.
- Losing a phone: rotate the key from the app; the app re‑signs a `REKEY` to each tag on the next pass (tags accept a signed rekey from the old key).

{: .question }
Does the gym want multi‑setter sync (shared history across phones) in v1? If yes, a small hosted backend (Supabase or Firebase) comes in earlier. See [Open questions](open-questions.html).

## Climber page (phase 3)

Reached via an NTAG213 sticker or QR on the bezel. Shows the route card, the crowd histogram, and lets a logged‑in climber vote once per route and log ascents. Votes from the web merge with tag votes in the cloud; the gateway or the next setter visit pushes the merged numbers back to the tag.
