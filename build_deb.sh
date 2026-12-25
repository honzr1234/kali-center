#!/bin/bash
# Kali Command Center - .deb build script (with dependency install)
# Usage: ./build_deb.sh [--skip-deps]
set -euo pipefail
umask 022

PROJECT_NAME="kali-center"
VERSION="1.1.0"
ARCH="all"   # pure Python, nothing compiled
BUILD_DIR="build_package"
PKG="$BUILD_DIR/$PROJECT_NAME"
LIB="$PKG/usr/lib/$PROJECT_NAME"
DOC="$PKG/usr/share/doc/$PROJECT_NAME"
SKIP_DEPS=0

for arg in "$@"; do
    case "$arg" in
        --skip-deps) SKIP_DEPS=1 ;;
        -h|--help)
            echo "Usage: ./build_deb.sh [--skip-deps]"
            echo "  --skip-deps   Skip installing apt dependencies before building."
            exit 0
            ;;
        *)
            echo "[!] Unknown argument: $arg"
            exit 1
            ;;
    esac
done

cd "$(dirname "$(readlink -f "$0")")"

if [ "$SKIP_DEPS" -eq 0 ] && command -v apt-get >/dev/null; then
    echo "[*] Installing build and runtime dependencies via apt-get..."
    APT_CMD="apt-get"
    if [ "$(id -u)" -ne 0 ]; then
        if command -v sudo >/dev/null; then
            APT_CMD="sudo apt-get"
        else
            echo "[!] Not root and sudo not found; skipping apt-get install."
            APT_CMD=""
        fi
    fi
    if [ -n "$APT_CMD" ]; then
        $APT_CMD update
        $APT_CMD install -y \
            dpkg-dev \
            python3 \
            python3-pyside6.qtwidgets \
            nmap \
            aircrack-ng \
            whatweb \
            nikto \
            gobuster \
            policykit-1 \
            wireless-tools \
            network-manager
    fi
elif [ "$SKIP_DEPS" -eq 0 ]; then
    echo "[!] apt-get not found; skipping automatic dependency installation."
fi

command -v dpkg-deb >/dev/null || { echo "[!] dpkg-deb not found. Install dpkg/dpkg-dev and rerun."; exit 1; }

for f in main.py wordlist.txt core core/modules/nmap.py core/modules/aircrack.py core/modules/webscan.py core/modules/netinfo.py core/modules/crypto.py ui/styles.qss LICENSE; do
    [ -e "$f" ] || { echo "[!] Missing required file: $f"; exit 1; }
done

echo "[*] Cleaning up old build directory..."
rm -rf "$BUILD_DIR"
mkdir -p "$PKG/DEBIAN" "$LIB" "$DOC" "$PKG/usr/bin" "$PKG/usr/share/applications"

# Application code (main.py, wordlist.txt, core, and ui stay together so relative imports/paths work)
cp main.py "$LIB/"
cp wordlist.txt "$LIB/"
cp -r core "$LIB/"
cp -r ui "$LIB/"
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
Comment=Unified GUI for Kali penetration testing tools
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
Recommends: aircrack-ng, whatweb, nikto, gobuster, wireless-tools, network-manager, policykit-1
Maintainer: honzr1234 <tawerard@gmail.com>
Description: A unified GUI for Kali penetration testing tools
 Desktop front end for Nmap, Aircrack-ng, Web Recon (WhatWeb/Nikto/Gobuster),
 local network diagnostics, and offline hash/password utilities.
CONTROL

# Permissions
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG" -type f -exec chmod 644 {} +
chmod 755 "$PKG/usr/bin/$PROJECT_NAME"

echo "[*] Building .deb package..."
dpkg-deb --root-owner-group --build "$PKG" "$BUILD_DIR/${PROJECT_NAME}_${VERSION}_${ARCH}.deb"
echo "[+] Build successful: $BUILD_DIR/${PROJECT_NAME}_${VERSION}_${ARCH}.deb"
echo "[*] Install with: sudo apt install ./$BUILD_DIR/${PROJECT_NAME}_${VERSION}_${ARCH}.deb"
