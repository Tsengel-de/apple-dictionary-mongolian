#!/usr/bin/env bash
# ==============================================================================
# Build Native macOS DMG Installer for Mongolian Dictionaries
# Part of the "Mongolian Language for All" initiative (tsengel.de)
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DIST_DIR="${REPO_ROOT}/dist"
DMG_STAGE="${REPO_ROOT}/dmg_stage"

mkdir -p "${DIST_DIR}"
rm -rf "${DMG_STAGE}"
mkdir -p "${DMG_STAGE}"

echo "[*] Staging dictionary bundles..."
cp -R "${REPO_ROOT}/build/Mongolian-Tsevel-Explanatory/objects/Mongolian-Tsevel-Explanatory.dictionary" "${DMG_STAGE}/"

echo "[*] Adding README.txt..."
cat << 'EOF' > "${DMG_STAGE}/README.txt"
Mongolian Dictionary for macOS
==============================
Tsevel Mongolian Explanatory Dictionary (30,626 entries with vertical script ribbons)
Part of the "Mongolian Language for All" initiative (https://tsengel.de)

EASY INSTALLATION:
------------------
1. Open Finder, press:
     Cmd + Shift + G
   Type:
     ~/Library/Dictionaries
   and press Enter.

2. Drag Mongolian-Tsevel-Explanatory.dictionary into your ~/Library/Dictionaries/ folder.

3. Open Dictionary.app:
   - Press Cmd + , to open Settings
   - Check the box for:
       * Монгол хэлний тайлбар толь (Цэвэл)

HOW TO USE SYSTEM-WIDE:
-----------------------
- Right-Click on any word in Safari/Notes/Mail -> Select Look Up "..."
- Or place cursor over any word and press: Ctrl + Cmd + D
- Or search in Spotlight (Cmd + Space) directly!

Enjoy! 🇲🇳
EOF

echo "[*] Creating DMG image..."
if command -v hdiutil &>/dev/null; then
    hdiutil create -volname "Mongolian Tsevel Dictionary" -srcfolder "${DMG_STAGE}" -ov -format UDZO "${DIST_DIR}/Mongolian-Dictionary-Tsevel-macOS.dmg"
else
    echo "[-] hdiutil not found (running on non-macOS host). Skipping local DMG creation."
fi
rm -rf "${DMG_STAGE}"

echo "[+] Staging completed successfully."
