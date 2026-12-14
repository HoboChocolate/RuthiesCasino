#!/bin/sh
# Puts a "Ruthie's Casino" icon on the desktop and in the app menu.
DIR="$(cd "$(dirname "$0")" && pwd)"
FILE="Ruthies-Casino.desktop"
CONTENT="[Desktop Entry]
Type=Application
Name=Ruthie's Casino
Comment=Video poker, keno and slots
Exec=python3 \"$DIR/ruthies_casino.py\"
Path=$DIR
Icon=$DIR/assets/icon.png
Terminal=false
Categories=Game;"
mkdir -p "$HOME/.local/share/applications"
printf '%s\n' "$CONTENT" > "$HOME/.local/share/applications/$FILE"
DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESK" ]; then
  printf '%s\n' "$CONTENT" > "$DESK/$FILE"
  chmod +x "$DESK/$FILE"
  gio set "$DESK/$FILE" metadata::trusted true 2>/dev/null
fi
echo "Done! Look for Ruthie's Casino on the desktop or in the app menu."
