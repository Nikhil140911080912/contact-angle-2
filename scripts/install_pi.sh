#!/usr/bin/env bash
# One-shot installer for Raspberry Pi OS (64-bit). Run from the project folder:
#     bash scripts/install_pi.sh
# Safe to re-run. Needs internet (apt + storage.googleapis.com + pub.dev).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
die() { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

say "Checking the system"
ARCH="$(uname -m)"
case "$ARCH" in
  aarch64|arm64) DART_ARCH=arm64 ;;
  x86_64)        DART_ARCH=x64 ;;   # lets you test on a normal Linux PC
  armv7l|armv6l) die "32-bit Raspberry Pi OS detected ($ARCH). Google's Dart SDK needs a 64-bit OS on the Pi. Re-flash 'Raspberry Pi OS (64-bit)' with Raspberry Pi Imager - the Pi 3B+ supports it. See docs/INSTALL.md." ;;
  *) die "Unsupported CPU architecture: $ARCH" ;;
esac
MEM_MB=$(awk '/MemTotal/ {printf "%d", $2/1024}' /proc/meminfo)
echo "CPU: $ARCH   RAM: ${MEM_MB} MB"

say "Installing system packages (needs sudo)"
sudo apt-get update
sudo apt-get install -y python3 python3-tk python3-pil python3-pil.imagetk \
     curl unzip ca-certificates xdg-utils ffmpeg fswebcam
# Camera apps were renamed in Raspberry Pi OS Bookworm (libcamera-* -> rpicam-*).
sudo apt-get install -y rpicam-apps 2>/dev/null || sudo apt-get install -y libcamera-apps 2>/dev/null \
  || echo "(No rpicam/libcamera apps from apt - fine unless you use the Pi camera module.)"

DART_VERSION="${DART_VERSION:-latest}"   # e.g. DART_VERSION=3.10.0 to pin
if command -v dart >/dev/null 2>&1; then
  DART="$(command -v dart)"
elif [ -x "$ROOT/dart-sdk/bin/dart" ]; then
  DART="$ROOT/dart-sdk/bin/dart"
else
  say "Downloading Dart SDK $DART_VERSION (linux-$DART_ARCH)"
  URL="https://storage.googleapis.com/dart-archive/channels/stable/release/${DART_VERSION}/sdk/dartsdk-linux-${DART_ARCH}-release.zip"
  curl -fL --retry 3 -o /tmp/dartsdk.zip "$URL" || die "Could not download $URL"
  rm -rf "$ROOT/dart-sdk"; unzip -q /tmp/dartsdk.zip -d "$ROOT" && rm /tmp/dartsdk.zip
  DART="$ROOT/dart-sdk/bin/dart"
fi
echo "Using $("$DART" --version 2>&1)"

say "Fetching Dart packages (image 4.5.4, xml 6.6.1, petitparser 7.0.1 are pinned in pubspec.yaml)"
"$DART" pub get

if [ "$MEM_MB" -lt 1500 ] && [ "$(swapon --noheadings | wc -l)" -eq 0 -o "$(free -m | awk '/Swap/ {print $2}')" -lt 1024 ]; then
  echo
  echo "NOTE: only ${MEM_MB} MB RAM and little swap. Compiling can run out of memory."
  echo "      If the next step is 'Killed', enlarge swap (docs/INSTALL.md, 'Swap') and re-run."
fi

say "Compiling the analysis engine (a few minutes on a Pi 3B+)"
bash "$ROOT/scripts/build_engine.sh" "$DART"

say "Self-test"
"$ROOT/build/contact_angle" selftest --data-dir "$ROOT/data/selftest"

say "Creating the desktop launcher"
bash "$ROOT/scripts/make_launcher.sh"

cat <<EOF

Installed.  Start the window with:   bash scripts/run_gui.sh
or from the desktop menu: Education > Contact Angle Analyzer.
EOF
