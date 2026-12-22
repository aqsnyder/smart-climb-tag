# Tag firmware

Firmware for the tag board (`hw/tag-board`, v0.2: Raytac AN54LV‑15, nRF54L15), on nRF Connect SDK v3.4.3 (Zephyr 4.4). It draws the screens, takes votes on the four domes, turns the screen with the accelerometer, and talks to the setter app over BLE ([protocol](../docs/ble-protocol.md)).

**Not yet run on hardware.** It builds for the tag board and for the nRF54L15 DK, and the logic is unit tested on a PC. Everything marked *guess* below needs a real board.

| Folder | |
|---|---|
| `src/core/` | Logic with no hardware in it: protocol, votes, buttons, orientation, screens. Unit tested. |
| `src/` | Drivers (`epd.c`, `accel.c`, `keys.c`, `battery.c`), BLE, storage, the main loop, and the bench commands (`bringup.c`) |
| `boards/sct/sct_tag/` | The tag board: pins, partitions, crystals |
| `tests/core/` | Unit tests, run on a PC. They check the shared vectors in `tools/vectors.json`. |
| `tools/preview.sh` | Draws every screen to an image file, no hardware needed |

## Build

```sh
mkdir sct-ws && cd sct-ws
git clone https://github.com/aqsnyder/smart-climb-tag
pip install west
west init -l --mf firmware/west.yml smart-climb-tag
west update --narrow -o=--depth=1
pip install -r zephyr/scripts/requirements-base.txt -r nrf/scripts/requirements-build.txt -r bootloader/mcuboot/scripts/requirements.txt
west sdk install -t arm-zephyr-eabi          # skip if you have the nRF Connect toolchain for v3.4.3
cd smart-climb-tag/firmware

# Bench image: shell and log over SWD. Use this one for bring-up.
west build -p -b sct_tag/nrf54l15/cpuapp --sysbuild -d build/bench . -- -DEXTRA_CONF_FILE=bringup.conf

# The image for a wall: no shell, no log.
west build -p -b sct_tag/nrf54l15/cpuapp --sysbuild -d build/release .

# nRF54L15 DK with the Waveshare driver HAT. Wiring is in boards/nrf54l15dk_nrf54l15_cpuapp.overlay.
west build -p -b nrf54l15dk/nrf54l15/cpuapp --sysbuild -d build/dk . -- -DEXTRA_CONF_FILE=bringup.conf

# Unit tests (Linux or WSL)
west build -p -b native_sim/native/64 --no-sysbuild -d build/test tests/core && build/test/zephyr/zephyr.exe
```

**On the DK, set VDD to 3.3 V first** (nRF Connect for Desktop, Board Configurator). It ships at 1.8 V, too low for the panel.

## Flash

SWD is J5, the TC2030‑NL pads on the bottom of the board. Use a J‑Link, or the DK's debug‑out header. Power the board from its cell (or 3.0 V on TP6 and GND); the probe only senses the voltage.

```sh
west flash -d build/bench --erase           # nrfutil. For plain J-Link tools: -r jlink
```

`--erase` also wipes the gym key and votes. Leave it out to keep them. Prebuilt files hold the bootloader and app in one hex: `nrfutil device program --firmware sct-tag-bench.hex --options chip_erase_mode=ERASE_ALL`.

Then open the shell: SEGGER **RTT Viewer**, device `nRF54L15_M33`, SWD, 4000 kHz. Type `sct`.

## Bring‑up, in order

Do one board to the end before populating the other nine.

| | Do | Expect |
|---|---|---|
| 1 | Before power: ohmmeter VBAT (TP6) to GND | Not a short |
| 2 | 3.0 V bench supply, limit 50 mA. Flash the bench image, open RTT | A log line `tag XXXXXXXX ready` |
| 3 | `sct selftest` | All PASS. A FAIL line names the part to check |
| 4 | Look at the panel | Test pattern, upright (FPC tail at the bottom), not mirrored. If not: `sct epd turn <0-3> [mirror]` until it is |
| 5 | Scope VGH (TP4) and VGL (TP5) during `sct epd fill black` | About +20 V and −20 V, steady through the refresh. This checks L2 = 10 µH and R2 = 2.2 Ω |
| 6 | `sct epd partial`, five times | The square moves, no full flash, `refresh` under 600 ms, little ghosting |
| 7 | `sct keys`, press each dome | The matching letter, one per press |
| 8 | Stand the board on edge, N (SW2) up: `sct acc up n`. Then E (SW1) up: `sct acc up e` | `stored`. Note the two numbers: they are the same for every board |
| 9 | `sct app`, `sct demo`, then turn the board and vote | The screen follows within about 1.5 s. Left is ▼, right is ▲, top and bottom are ✓ |
| 10 | `python3 tools/tagtool.py scan` (or nRF Connect on a phone) | The tag's ID, battery and flags |
| 11 | `sct wipe`. Hold ✓ for 2 s, then claim and assign with the setter app, or with `tagtool.py` | The route shows. `tagtool.py badsig` is refused |
| 12 | Vote, wait 5 minutes, pull the power, power up | Route and votes are back |
| 13 | Change `VERSION`, build, enable updates from the app or `tagtool.py command <id> DFU_ENABLE`, send `dfu_application.zip` with nRF Connect Device Manager | The new version in `sct info`. A build that can't start BLE is rolled back |
| 14 | **Release image**, probe unplugged, power cycled. Cut JP1, PPK2 across TP6 and TP1 | Goal: under 10 µA average with 2 s advertising ([power budget](../docs/power.md#power-budget-estimate)). The bench image draws much more |
| 15 | Hold ✓ + ▼ for 5 s | "Off" on the screen, well under 1 µA. A 2 s hold wakes it |

Send Claude the output of steps 3 to 9 and the numbers get built in as defaults.

### Guesses to replace with measurements

| Guess | Where | Checked in step |
|---|---|---|
| Panel sits upright with its tail at the bottom | `panel-quarter` in the board's `.dts` | 4 |
| How U2 sits (quarter 0, not mirrored) | `SCT_ACC_QUARTER`, `SCT_ACC_MIRROR` in `Kconfig` | 8 |
| 32 kHz crystal load 17 pF per pin, 32 MHz 15 pF | `lfxo`, `hfxo` in the `.dts` | 10, 11. Dropped connections point here |
| Motion threshold 190 mg | `SCT_MOTION_THRESHOLD_MG` | 9, and on a real wall |
| Full refresh after 40 partial ones | `SCT_FULL_REFRESH_EVERY` | 6 |
| Battery percentage curve | `src/battery.c` | Over the pilot |

## Signing key

Update images are signed with **MCUboot's public example key**, so today anyone can sign an image a tag would accept (it must still be told to open updates by someone with the gym key). That is fine on the bench. Before a tag goes on a wall:

1. Make a private key: `imgtool keygen -k sct-tag.pem -t ed25519`. Keep it out of this repo, with a backup. Lose it and tags can only be updated over SWD.
2. Add `SB_CONFIG_BOOT_SIGNATURE_KEY_FILE="/path/to/sct-tag.pem"` to the build.
3. Flash those tags over SWD once. The key is part of the bootloader and can't be changed over BLE.

Debug access also stays open (the gym key can be read over SWD by someone who opens a tag). Closing it is a decision for the pilot.

## Third‑party files

- `third_party/qrcodegen/`: QR Code generator by Project Nayuki, MIT (licence in the file header).
- `src/fonts/fonts.c`: made by `tools/gen_fonts.py` from [Inter](https://rsms.me/inter/), SIL Open Font License 1.1.
