#!/bin/sh
# SPDX-FileCopyrightText: 2026 azyl.ai
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Install Azyl Terminal for the current user (no root needed).
#   ./install.sh            install into ~/.local
#   ./install.sh uninstall  remove it again
set -e

PREFIX="${PREFIX:-$HOME/.local}"
BINDIR="$PREFIX/bin"
APPDIR="$PREFIX/share/azyl-terminal"
DESKTOP="$PREFIX/share/applications/ai.azyl.Terminal.desktop"
ICON="$PREFIX/share/icons/hicolor/scalable/apps/ai.azyl.Terminal.svg"
METAINFO="$PREFIX/share/metainfo/ai.azyl.Terminal.metainfo.xml"

if [ "$1" = "uninstall" ]; then
    rm -rf "$APPDIR" "$BINDIR/azyl-terminal" "$DESKTOP" "$ICON" "$METAINFO"
    echo "Azyl Terminal removed."
    exit 0
fi

# Runtime dependencies (already present on a default Fedora Workstation)
missing=$(python3 - <<'EOF'
import gi
for ns, ver in (("Gtk", "4.0"), ("Adw", "1"), ("Vte", "3.91")):
    try:
        gi.require_version(ns, ver)
    except ValueError:
        print(ns, end=" ")
EOF
)
if [ -n "$missing" ]; then
    echo "Missing libraries: $missing"
    echo "  Fedora:        sudo dnf install gtk4 libadwaita vte291-gtk4 python3-gobject"
    echo "  Ubuntu/Debian: sudo apt install gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-vte-3.91 python3-gi"
    echo "  Arch:          sudo pacman -S gtk4 libadwaita vte4 python-gobject"
    exit 1
fi

cd "$(dirname "$0")"
mkdir -p "$BINDIR" "$APPDIR" "$(dirname "$DESKTOP")" "$(dirname "$ICON")" "$(dirname "$METAINFO")"

rm -rf "$APPDIR/azyl_terminal"
cp -r azyl_terminal "$APPDIR/"
find "$APPDIR" -name __pycache__ -prune -exec rm -rf {} +

cat > "$BINDIR/azyl-terminal" <<EOF
#!/bin/sh
PYTHONPATH="$APPDIR\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m azyl_terminal "\$@"
EOF
chmod +x "$BINDIR/azyl-terminal"

sed "s|@BINDIR@|$BINDIR|g" data/ai.azyl.Terminal.desktop.in > "$DESKTOP"
cp data/icons/ai.azyl.Terminal.svg "$ICON"
cp data/ai.azyl.Terminal.metainfo.xml "$METAINFO"

update-desktop-database -q "$(dirname "$DESKTOP")" 2>/dev/null || true
gtk-update-icon-cache -q "$PREFIX/share/icons/hicolor" 2>/dev/null || true

echo "Azyl Terminal installed. Find it in Activities, or run: azyl-terminal"
