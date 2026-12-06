#!/usr/bin/env bash
# Compile bin/contact_angle.dart to a native executable: build/contact_angle
# Usage: bash scripts/build_engine.sh [path/to/dart]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DART="${1:-$(command -v dart || echo "$ROOT/dart-sdk/bin/dart")}"
[ -x "$DART" ] || { echo "dart not found. Run scripts/install_pi.sh first." >&2; exit 1; }
mkdir -p build
if "$DART" compile exe bin/contact_angle.dart -o build/contact_angle; then
  echo "Built build/contact_angle (native)"
else
  echo "Native compile failed (often out of memory). Falling back to a kernel snapshot..." >&2
  "$DART" compile kernel bin/contact_angle.dart -o build/contact_angle.dill
  printf '#!/usr/bin/env bash\nD="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\nexec "%s" "$D/contact_angle.dill" "$@"\n' "$DART" > build/contact_angle
  chmod +x build/contact_angle
  echo "Built build/contact_angle.dill (slower start-up, same results)"
fi
