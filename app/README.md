# Setter app

Flutter app for setters: finds tags over BLE, claims them by QR, writes problems, reads votes, strips a zone on reset night. Design in [docs/app-ux.md](../docs/app-ux.md), bytes in [docs/ble-protocol.md](../docs/ble-protocol.md).

## Get it on a phone

- **Android:** open the latest green [app workflow run](https://github.com/aqsnyder/smart-climb-tag/actions/workflows/app.yml), download `setter-apk`, unzip, install. Newer builds install over older ones. **Don't uninstall:** that deletes the gym key, and claimed tags then only answer another phone that has it. Share the gym to a second phone first (Gym, Add a setter).
- **iPhone:** needs a Mac with Xcode (`flutter run --release`) or a paid Apple developer account for TestFlight. CI only checks that it compiles.
- **No tags yet:** choose *Look around with simulated tags* on the first screen, or `flutter run --dart-define=DEMO=true`.

Test builds are signed with a public key (`android/app/pilot.keystore`). A store release needs a private one.

## Layout

| Path | What |
|---|---|
| `lib/protocol/` | Bytes, signing, QR. Pure Dart, tested against `../tools/vectors.json` |
| `lib/ble/transport.dart` | The radio interface. `universal_radio.dart` is the phone, `sim_radio.dart` a simulated wall that follows the protocol, refusals included |
| `lib/ble/tag_session.dart` | One connection: sign, write, read back the result |
| `lib/data/` | Gym settings, problems, archive, and `app_state.dart` with every tag operation |
| `lib/ui/` | Screens |

`flutter test` runs everything without hardware. Protocol changes start in `tools/tagproto.py`, not here.

## Bring-up test with a real tag

Do these in order; each one needs the one before. If one fails, note the message on the phone and compare with nRF Connect.

| # | Do | Expect |
|---|---|---|
| 1 | Start a gym, stand by a powered, unclaimed tag | *New tag XXXX* on the Wall tab within 5 s, battery % plausible. Nothing: check in nRF Connect that the scan response has the service UUID |
| 2 | Hold ✓ 2 s on the tag, scan the QR | *New problem* opens. The tag leaves the QR screen |
| 3 | Pick grade, colour, zone, Write to tag | Tag shows it. Time it from step 2: under 30 s (S-3) |
| 4 | Vote 5 times on the tag, open the problem | 5 votes, same median as the tag |
| 5 | Edit the grade | Tag redraws, votes still there |
| 6 | Menu: Flash this tag, then Level the base | Screen flashes; tag shows the tilt |
| 7 | Pull the cell, put it back, reopen | Problem and votes still there (F-8) |
| 8 | Retire, then Undo | Tag goes idle, then shows the problem with 0 votes |
| 9 | Walk out of range during a write | Clear message on the phone, no half-written problem on the tag |
| 10 | Scan an old photo of a QR on a factory-reset tag | Refused as expired |
| 11 | Join from a second phone, edit the same tag | Works; first phone shows the change |
| 12 | Set the gym to Font with a V-scale problem up, write a new one | Old votes in the CSV export, new scale on the tag |
| 13 | 5+ tags powered: scan one | Opens exactly that tag |
| 14 | Reset night with those tags | All retired, votes in the CSV |

## Not built yet

Setter stats, rotating the gym key when a phone is lost (`REKEY`), firmware update, factory reset and ship mode from the app, sync between phones.
