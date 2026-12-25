#!/bin/bash
# Kali Command Center - .deb build script
# Usage: ./build_deb.sh
set -euo pipefail
umask 022

PROJECT_NAME="kali-center"
VERSION="1.0"
ARCH="all"   # pure Python, nothing compiled
BUILD_DIR="build_package"
PKG="$BUILD_DIR/$PROJECT_NAME"
LIB="$PKG/usr/lib/$PROJECT_NAME"
DOC="$PKG/usr/share/doc/$PROJECT_NAME"

cd "$(dirname "$(readlink -f "$0")")"

command -v dpkg-deb >/dev/null || { echo "[!] dpkg-deb not found (Arch: sudo pacman -S dpkg)"; exit 1; }
for f in main.py core core/modules/nmap.py LICENSE; do
    [ -e "$f" ] || { echo "[!] Missing required file: $f"; exit 1; }
done

echo "[*] Cleaning up old build directory..."
rm -rf "$BUILD_DIR"
mkdir -p "$PKG/DEBIAN" "$LIB" "$DOC" "$PKG/usr/bin" "$PKG/usr/share/applications"

# Application code (main.py and its modules stay together so imports work)
cp main.py "$LIB/"
cp -r core "$LIB/"
if [ -d ui ]; then cp -r ui "$LIB/"; fi
find "$LIB" -name '__pycache__' -type d -prune -exec rm -rf {} +
cp LICENSE "$DOC/copyright"

# Launcher: provides the "kali-center" command
cat > "$PKG/usr/bin/$PROJECT_NAME" <<LAUNCHER
#!/bin/sh
exec /usr/bin/python3 -B /usr/lib/$PROJECT_NAME/main.py "\$@"
LAUNCHER

# Application menu entry
cat > "$PKG/usr/share/applications/$PROJECT_NAME.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Kali Command Center
Comment=GUI for Kali penetration testing tools
Exec=$PROJECT_NAME
Icon=utilities-terminal
Terminal=false
Categories=System;Security;
DESKTOP

cat > "$PKG/DEBIAN/control" <<CONTROL
Package: $PROJECT_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Depends: python3, python3-pyside6.qtwidgets, nmap
Recommends: aircrack-ng
Maintainer: honzr1234 <tawerard@gmail.com>
Description: A unified GUI for Kali penetration testing tools
 Desktop front end for tools such as Nmap, with live console output.
CONTROL

# Permissions
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG" -type f -exec chmod 644 {} +
chmod 755 "$PKG/usr/bin/$PROJECT_NAME"

echo "[*] Building .deb package..."
dpkg-deb --root-owner-group --build "$PKG" "$BUILD_DIR/$PROJECT_NAME.deb"
echo "[+] Build successful: $BUILD_DIR/$PROJECT_NAME.deb"
