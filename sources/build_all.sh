#!/bin/sh
# Rebuild every Badkhat font from the UFO sources.
#   pip install -r requirements.txt
#   sh sources/build_all.sh <output_dir>
# Output: <output_dir>/{Main,FaNum,NoEn}/Badkhat*/{Variable,TTF,Webfonts}
set -e
OUT="${1:?usage: build_all.sh <output_dir>}"
HERE="$(cd "$(dirname "$0")" && pwd)"
VF="$OUT/_vf"
mkdir -p "$VF"
fontmake -m "$HERE/ufo/Badkhat/Badkhat.designspace" -o variable --output-dir "$VF" --no-production-names
python3 -I "$HERE/release_fonts.py" "$OUT" "$VF/Badkhat-VF.ttf"
rm -rf "$VF"
