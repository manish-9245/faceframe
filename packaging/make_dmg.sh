#!/usr/bin/env bash
# Build dist/faceframe-macos-<arch>.dmg from dist/faceframe.app (run after pyinstaller).
set -euo pipefail
cd "$(dirname "$0")/.."
ARCH=$(uname -m); OUT="dist/faceframe-macos-${ARCH}.dmg"; STAGE=$(mktemp -d)
cp -R dist/faceframe.app "$STAGE/"; ln -s /Applications "$STAGE/Applications"
rm -f "$OUT"; hdiutil create -volname faceframe -srcfolder "$STAGE" -ov -format UDZO "$OUT" >/dev/null
rm -rf "$STAGE"; echo "$OUT"
