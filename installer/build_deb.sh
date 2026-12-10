#!/bin/bash
set -e
VERSION=1.0.0
PKG=pkg
rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/pdf-reference-assistant" "$PKG/usr/bin" "$PKG/usr/share/applications"
cp -r dist/PDFReferenceAssistant/* "$PKG/opt/pdf-reference-assistant/"
ln -s /opt/pdf-reference-assistant/PDFReferenceAssistant "$PKG/usr/bin/pdf-reference-assistant"
cp installer/pdf-reference-assistant.desktop "$PKG/usr/share/applications/"
cat > "$PKG/DEBIAN/control" << CTRL
Package: pdf-reference-assistant
Version: $VERSION
Section: education
Priority: optional
Architecture: amd64
Depends: libgl1, libglib2.0-0
Maintainer: You <you@example.com>
Description: PDF Reference Assistant
 Ask questions and get answers from your own PDFs (including scanned ones) with sources.
CTRL
dpkg-deb --build "$PKG" "PDFReferenceAssistant_${VERSION}_amd64.deb"
