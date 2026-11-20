#!/bin/sh
# Full pipeline: generate masters -> compile -> release set -> every test.
#   sh tests/run_all.sh <path/to/dastkhat-font checkout>
set -e
UP="${1:?usage: run_all.sh <dastkhat-font checkout>}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(mktemp -d)"
python3 -I "$HERE/sources/make_badkhat.py" "$UP/sources/ufo" "$HERE/sources/ufo/Badkhat"
sh "$HERE/sources/build_all.sh" "$OUT"
VF="$OUT/Main/Badkhat/Variable/Badkhat[MESS,wght].ttf"
ORIG="$UP/fonts/Main/Dastkhat/Variable/Dastkhat[wght].ttf"
python3 "$HERE/tests/test_sources.py" "$UP/sources/ufo" "$HERE/sources/ufo/Badkhat"
python3 "$HERE/tests/test_fonts.py" "$OUT" "$ORIG"
python3 "$HERE/tests/test_shaping.py" "$ORIG" "$VF"
python3 "$HERE/tests/test_shaping.py" "$ORIG" "$OUT/Main/Badkhat/Webfonts/Badkhat-Variable-core.woff2"     # the light web file must shape the same too
python3 "$HERE/tests/legibility.py" "$VF"
echo "ALL TESTS PASSED (release set in $OUT)"
