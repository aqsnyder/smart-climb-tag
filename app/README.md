# Setter app

Flutter app for setters: finds tags over BLE, claims them by QR, writes problems, reads votes, strips a zone on reset night. Design in [docs/app-ux.md](../docs/app-ux.md), bytes in [docs/ble-protocol.md](../docs/ble-protocol.md).

## Get it on a phone

Both files come from the latest green [app workflow run](https://github.com/aqsnyder/smart-climb-tag/actions/workflows/app.yml) (sign in to GitHub, scroll to *Artifacts*, unzip the download).

**Before you delete the app or change phones,** share the gym to a second phone (Gym, *Add a setter*). Claimed tags only answer to the gym key. Android deletes it with the app; an iPhone keeps it and offers it on the next install, but only when the app is signed by the same Apple Account.

### Android (7.0 or newer)

1. Download `setter-apk` on the phone, open `app-release.apk` and allow installing from this source.
2. Allow *Nearby devices* when asked. Android 11 and older ask for *Location* instead, and Location must also be switched on, or Android hides all Bluetooth scans.
3. Newer builds install over older ones and keep the gym.

Test builds are signed with a public key (`android/app/pilot.keystore`). A store release needs a private one.

### iPhone from a Windows PC, free (iOS 15 or newer)

Apple only runs apps signed for your account, so [Sideloadly](https://sideloadly.io) signs it while installing. A free Apple Account is enough.

1. On the PC, install Sideloadly and the iTunes from Apple's website, not the Microsoft Store one.
2. Plug in the iPhone and tap *Trust*. Drop `climb-setter-unsigned.ipa` from `setter-ipa` into Sideloadly, enter your Apple Account and press *Start*.
3. On the iPhone, turn on Settings > Privacy & Security > Developer Mode (it restarts), then trust your account under Settings > General > VPN & Device Management.
4. Open the app and allow Bluetooth.

It stops opening after **7 days**; install it again the same way, over the old one, and the gym stays. Sideloadly can refresh it by itself when the phone is on the same Wi-Fi as the PC. A free account is limited to 3 sideloaded apps at a time. Sideloadly is third-party software that you give your Apple password to; a separate Apple Account just for this is the careful choice.

### TestFlight

The way to hand it to other setters with iPhones: they install from Apple's TestFlight app, with no PC and no 7-day limit. It needs a paid Apple Developer membership. Once there is one:

1. In App Store Connect, add an app with the bundle ID `io.github.aqsnyder.smartClimbSetter`.
2. Under Users and Access > Integrations, make an App Store Connect API key with the **Admin** role. Lower roles can't create the signing certificate.
3. In the GitHub repo settings, add these Actions secrets: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8` (the text of the `.p8` file) and `APPLE_TEAM_ID`.
4. Run [app-testflight](https://github.com/aqsnyder/smart-climb-tag/actions/workflows/app-testflight.yml) from the Actions tab, then answer Apple's encryption question for the build.

The build half of that workflow runs on every change. The signing and upload half has never run, because it needs the account.

### No tags yet

Choose *Look around with simulated tags* on the first screen, or `flutter run --dart-define=DEMO=true`.

### Where the two differ

- iPhones never show an app the tag's Bluetooth address, so nothing uses it; tags are matched by tag ID everywhere.
- iPhones cache a tag's list of characteristics. After a firmware change to that list, switch Bluetooth off and on, or the app may talk to the old one.
- The iPhone app also runs on an iPad, in an iPhone-sized window.

## Layout

| Path | What |
|---|---|
| `lib/protocol/` | Bytes, signing, QR. Pure Dart, tested against `../tools/vectors.json` |
| `lib/ble/transport.dart` | The radio interface. `universal_radio.dart` is the phone, `sim_radio.dart` a simulated wall that follows the protocol, refusals included |
| `lib/ble/tag_session.dart` | One connection: sign, write, read back the result |
| `lib/data/` | Gym settings, problems, archive, and `app_state.dart` with every tag operation |
| `lib/ui/` | Screens |

`flutter test` runs everything without hardware. `flutter test integration_test` runs on a connected phone and **replaces the gym on it**; CI does that on an Android emulator and an iPhone simulator. `tool/make_icons.py` draws the app icon. Protocol changes start in `tools/tagproto.py`, not here.

## Bring-up test with a real tag

Do these in order, on one Android phone and one iPhone; each one needs the one before. If one fails, note the message on the phone and compare with nRF Connect.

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
| 11 | Join from the other kind of phone, edit the same tag | Works; first phone shows the change |
| 11b | Switch Bluetooth off and on with the app open | It says so, then the wall comes back by itself |
| 12 | Set the gym to Font with a V-scale problem up, write a new one | Old votes in the CSV export, new scale on the tag |
| 13 | 5+ tags powered: scan one | Opens exactly that tag |
| 14 | Reset night with those tags | All retired, votes in the CSV |

## Not built yet

Setter stats, rotating the gym key when a phone is lost (`REKEY`), firmware update, factory reset and ship mode from the app, sync between phones.
