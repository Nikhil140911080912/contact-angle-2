#!/usr/bin/env bash
# Adds "Contact Angle Analyzer" to the desktop menu (current user only).
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/contact-angle-analyzer.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Contact Angle Analyzer
Comment=Sessile-drop water contact angle from a photo
Exec=bash "$ROOT/scripts/run_gui.sh"
Path=$ROOT
Terminal=false
Categories=Education;Science;
EOF
echo "Launcher written to ~/.local/share/applications/contact-angle-analyzer.desktop"
