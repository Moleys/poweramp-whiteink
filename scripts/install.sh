#!/usr/bin/env bash
# Install the built APK on the connected device and open the skin's info screen.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APK="${1:-$HERE/dist/WhiteInk-1.0.apk}"

[ -f "$APK" ] || { echo "APK not found: $APK (run scripts/build-apk.sh first)" >&2; exit 1; }

echo "==> installing $APK"
adb install -r "$APK"

echo "==> checking Poweramp is installed"
adb shell pm path com.maxmpz.audioplayer >/dev/null 2>&1 || \
    echo "    WARNING: com.maxmpz.audioplayer not found on device"

echo "==> opening White Ink"
adb shell am start -n com.poweramp.v3.skins.whiteink/.SkinInfoActivity
