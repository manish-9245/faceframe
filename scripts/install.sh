#!/usr/bin/env bash
# faceframe installer:  curl -fsSL https://faceframe.buildwithmanish.com/install.sh | bash
set -euo pipefail
REPO="git+https://github.com/manish-9245/faceframe.git"
say() { printf '\033[1m==>\033[0m %s\n' "$*"; }
die() { printf '\033[31merror:\033[0m %s\n' "$*" >&2; exit 1; }

PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then PY="$c"; break; fi
done
[ -n "$PY" ] || die "Python 3.10+ is required. On macOS: brew install python"
command -v ffmpeg >/dev/null || say "ffmpeg not found: photos will work, videos need it. macOS: brew install ffmpeg"

if command -v pipx >/dev/null; then
  say "Installing with pipx"; pipx install --force --python "$PY" "$REPO"
else
  DIR="${FACEFRAME_VENV:-$HOME/.faceframe/venv}"; say "Installing into $DIR"
  "$PY" -m venv "$DIR"; "$DIR/bin/pip" install -q -U pip; "$DIR/bin/pip" install -q "$REPO"
  mkdir -p "$HOME/.local/bin"; ln -sf "$DIR/bin/faceframe" "$HOME/.local/bin/faceframe"
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) say "Add this to your shell profile:  export PATH=\"\$HOME/.local/bin:\$PATH\"";; esac
fi
say "Done. Run:  faceframe"
