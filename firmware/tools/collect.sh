#!/bin/sh
# Gather the files to flash: firmware/tools/collect.sh <folder with release/ bench/ dk/ builds> <output folder>
# <name>.hex = bootloader + app, for SWD. <name>-update.zip = for nRF Connect Device Manager, over BLE.
set -e
: "${ZEPHYR_BASE:=$(west topdir)/zephyr}"
mkdir -p "$2"
for b in release bench dk; do
	[ -d "$1/$b" ] || continue
	python3 "$ZEPHYR_BASE/scripts/build/mergehex.py" -o "$2/sct-tag-$b.hex" \
		"$1/$b/mcuboot/zephyr/zephyr.hex" "$1/$b/firmware/zephyr/zephyr.signed.hex"
	cp "$1/$b/dfu_application.zip" "$2/sct-tag-$b-update.zip"
done
