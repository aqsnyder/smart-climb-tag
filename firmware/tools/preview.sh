#!/bin/sh
# Draw every tag screen on a PC: firmware/tools/preview.sh [output folder]. Needs a C compiler.
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-/tmp/sct-screens}
mkdir -p "$out"
bin=$(mktemp)
trap 'rm -f "$bin"' EXIT
cc -std=gnu11 -Wall -Wextra -O1 -I"$here/src/core" -I"$here/third_party/qrcodegen" -o "$bin" "$here/tools/preview.c" \
	"$here"/src/core/*.c "$here/src/fonts/fonts.c" "$here/third_party/qrcodegen/qrcodegen.c" \
	"$here/tests/core/src/hmac_host.c" -lm
"$bin" "$out"
echo "screens in $out"
