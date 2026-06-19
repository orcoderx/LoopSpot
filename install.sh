#!/usr/bin/env bash
# LoopSpot installer — register app in system launcher
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
NAME="LoopSpot VM Manager"

echo "Installing $NAME ..."

# Ensure dependencies installed
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 not found."
    exit 1
fi

# Setup venv if needed
if [ ! -d "$HERE/.venv" ]; then
    echo "  → Creating virtual environment..."
    python3 -m venv "$HERE/.venv"
fi

echo "  → Installing requirements..."
"$HERE/.venv/bin/pip" install -q -r "$HERE/requirements.txt" 2>/dev/null || true

# Register desktop file with absolute paths
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/loopspot.desktop" << EOF
[Desktop Entry]
Name=$NAME
Comment=Manage deb-tower VirtualBox VM
Exec=$HERE/loopspot.sh
Path=$HERE
Icon=$HERE/icon.png
Terminal=false
Type=Application
Categories=Utility;System;
StartupNotify=true
EOF

chmod +x "$HOME/.local/share/applications/loopspot.desktop"

# Update desktop database
if command -v update-desktop-database &>/dev/null; then
    update-desktop-database "$HOME/.local/share/applications/" 2>/dev/null || true
fi

echo ""
echo "✅  $NAME installed."
echo ""
echo "Launch from GNOME Activities (Super key) → search 'LoopSpot'"
echo "Or run directly:  $HERE/loopspot.sh"
echo ""
echo "To uninstall:  rm ~/.local/share/applications/loopspot.desktop"
