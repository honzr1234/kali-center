#!/bin/bash

# Kali Command Center - .deb Build Script
# Usage: ./build_deb.sh

PROJECT_NAME="kali-center"
VERSION="1.0"
ARCH="amd64"
BUILD_DIR="build_package"

echo "[*] Cleaning up old build directory..."
rm -rf $BUILD_DIR
mkdir -p $BUILD_DIR/$PROJECT_NAME

# Copy source files
cp -r core $BUILD_DIR/$PROJECT_NAME/
cp main.py $BUILD_DIR/$PROJECT_NAME/
cp requirements.txt $BUILD_DIR/$PROJECT_NAME/
cp ui $BUILD_DIR/$PROJECT_NAME/ 2>/dev/null || true

# Create debian directory
mkdir -p $BUILD_DIR/$PROJECT_NAME/debian

# Create control file
cat <<EOF > $BUILD_DIR/$PROJECT_NAME/debian/control
Package: $PROJECT_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: honzr1234 <tawerard@gmail.com>
Description: A unified GUI for Kali penetration testing tools.
Depends: python3, python3-pyside6, nmap, aircrack-ng
EOF

# Create install file
cat <<EOF > $BUILD_DIR/$PROJECT_NAME/debian/install
main.py usr/bin/
core/ usr/lib/$PROJECT_NAME/
ui/ usr/share/$PROJECT_NAME/
requirements.txt usr/share/$PROJECT_NAME/
EOF

# Create empty files for directories
touch $BUILD_DIR/$PROJECT_NAME/debian/copyright
touch $BUILD_DIR/$PROJECT_NAME/debian/changelog

echo "[*] Building .deb package..."
dpkg-deb --build $BUILD_DIR/$PROJECT_NAME

if [ $? -eq 0 ]; then
    echo "[+] Build successful: $BUILD_DIR/$PROJECT_NAME.deb"
else
    echo "[!] Build failed."
fi
