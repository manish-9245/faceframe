#!/usr/bin/env bash
# Build dist/faceframe-macos-<arch>.dmg from dist/faceframe.app (run after pyinstaller).
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="dist/faceframe-macos-$(uname -m).dmg"; rm -f "$OUT"
python -m dmgbuild -s packaging/dmg_settings.py faceframe "$OUT" >/dev/null
echo "$OUT"
