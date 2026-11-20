#!/bin/sh
# Local equivalent of the release workflow: sh sources/make_release_zip.sh <version>   -> dist/Badkhat-<version>.zip
set -e
VER="${1:?usage: make_release_zip.sh <version, e.g. 1.000>}"
cd "$(dirname "$0")/.."
rm -rf "dist/Badkhat-$VER"; mkdir -p "dist/Badkhat-$VER"
cp -r fonts Webfonts OFL.txt THIRD-PARTY-NOTICES.txt AUTHORS.txt FONTLOG.txt README.md "dist/Badkhat-$VER/"
(cd dist && zip -qr "Badkhat-$VER.zip" "Badkhat-$VER")
echo "dist/Badkhat-$VER.zip"
