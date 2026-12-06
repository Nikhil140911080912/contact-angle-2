#!/usr/bin/env bash
# Start the desktop window.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
[ -x build/contact_angle ] || { echo "Engine not built - run: bash scripts/install_pi.sh" >&2; exit 1; }
exec python3 -m gui "$@"
