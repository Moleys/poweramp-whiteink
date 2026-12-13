#!/usr/bin/env bash
# Build the White Ink skin APK WITHOUT Android Studio / Gradle.
#
# Requires a JDK (8..21) and Android build-tools (aapt2, zipalign, apksigner) plus
# one SDK platform android.jar. Everything else (Poweramp resources) is in this repo's
# sibling checkout, or point POWERAMP_APK at your own Poweramp APK.
#
#   ./scripts/build-apk.sh
#   POWERAMP_APK=/path/to/base.apk ./scripts/build-apk.sh
#   ANDROID_JAR=/path/to/android.jar ./scripts/build-apk.sh
#
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

APP_ID="com.poweramp.v3.skins.whiteink"
BUILD_DIR="$PROJECT_DIR/build"
DIST_DIR="$PROJECT_DIR/dist"
KEYSTORE_DIR="$PROJECT_DIR/keystore"
# CI can supply its own signing key; otherwise a throwaway debug key is generated.
KEYSTORE="${SIGNING_KEYSTORE:-$KEYSTORE_DIR/whiteink-debug.keystore}"
KS_PASS="${SIGNING_STORE_PASS:-whiteink}"
KEY_PASS="${SIGNING_KEY_PASS:-$KS_PASS}"
KS_ALIAS="${SIGNING_KEY_ALIAS:-whiteink}"

log() { printf '\033[1m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------- android.jar ---
ANDROID_JAR="${ANDROID_JAR:-}"
SDK_BASES=(
    "${ANDROID_HOME:-}" "${ANDROID_SDK_ROOT:-}" "$HOME/Android/Sdk"
    /www/zx/piliplus-mod/sdk/android-sdk /usr/lib/android-sdk
)
if [ -z "$ANDROID_JAR" ]; then
    for base in "${SDK_BASES[@]}"; do
        [ -n "$base" ] && [ -d "$base/platforms" ] || continue
        # prefer a stable platform (android-36), fall back to the newest preview
        pick="$(ls -d "$base"/platforms/android-* 2>/dev/null | sort -V | grep -E '/android-[0-9]+$' | tail -n 1)"
        [ -n "$pick" ] || pick="$(ls -d "$base"/platforms/android-* 2>/dev/null | sort -V | tail -n 1)"
        if [ -n "$pick" ] && [ -f "$pick/android.jar" ]; then ANDROID_JAR="$pick/android.jar"; break; fi
    done
fi
[ -n "$ANDROID_JAR" ] && [ -f "$ANDROID_JAR" ] || die "android.jar not found. Set ANDROID_JAR=/path/to/android.jar"
log "android.jar      $ANDROID_JAR"

# --------------------------------------------------------------- build-tools ---
AAPT2="${AAPT2:-}"; ZIPALIGN="${ZIPALIGN:-}"; APKSIGNER="${APKSIGNER:-}"; DX="${DX:-}"
if [ -z "$AAPT2" ] || [ -z "$DX" ]; then
    bt=""
    for base in "${SDK_BASES[@]}"; do
        [ -n "$base" ] && [ -d "$base/build-tools" ] || continue
        while IFS= read -r d; do
            if [ -x "$d/aapt2" ]; then bt="$d"; break 2; fi
        done < <(ls -d "$base"/build-tools/*/ 2>/dev/null | sort -V -r)
    done
    [ -n "$bt" ] || die "Android build-tools not found (need aapt2)."
    AAPT2="$bt/aapt2"; ZIPALIGN="$bt/zipalign"; APKSIGNER="$bt/apksigner"
    # build-tools 30+ ship d8, older ones dx; the Debian package uses dx.
    if [ -x "$bt/d8" ]; then DX="$bt/d8"; else DX="$bt/dx"; fi
fi
[ -x "$AAPT2" ] || die "aapt2 not executable: $AAPT2"
log "aapt2            $AAPT2"

# ------------------------------------------------------------ poweramp res -----
POWERAMP_RES="${POWERAMP_APK:-}"
if [ -z "$POWERAMP_RES" ] && [ -f "$PROJECT_DIR/local.properties" ]; then
    POWERAMP_RES="$(sed -n 's/^poweramp\.apk=//p' "$PROJECT_DIR/local.properties" | tail -n 1)"
    case "$POWERAMP_RES" in
        ''|/*) ;;
        *) POWERAMP_RES="$PROJECT_DIR/$POWERAMP_RES" ;;
    esac
fi
if [ -z "$POWERAMP_RES" ]; then
    for candidate in \
        "$PROJECT_DIR/../paapi/Poweramp-build-1039-resources.zip" \
        "$PROJECT_DIR/../powerampapi/Poweramp-build-1039-resources.zip" \
        "$PROJECT_DIR/Poweramp-build-1039-resources.zip"; do
        if [ -f "$candidate" ]; then POWERAMP_RES="$candidate"; break; fi
    done
fi
[ -n "$POWERAMP_RES" ] && [ -f "$POWERAMP_RES" ] || \
    die "Poweramp resources APK not found. Set POWERAMP_APK=/path/to/Poweramp.apk (or the *-resources.zip from the skin SDK)."
log "poweramp res     $POWERAMP_RES"

# -------------------------------------------------------------------- build ----
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR/gen" "$BUILD_DIR/classes" "$DIST_DIR"

# --------------------------------------------------------------- colour audit --
# Static check that no text/icon in Poweramp's style graph ends up light-on-light
# under this skin. Skipped when the Tableau reference resources are absent.
if [ "${SKIP_AUDIT:-0}" != "1" ] && command -v python3 >/dev/null 2>&1; then
    log "colour audit"
    set +e
    python3 "$PROJECT_DIR/scripts/audit-colors.py" > "$BUILD_DIR/audit.txt" 2>&1
    audit_rc=$?
    set -e
    tail -n 4 "$BUILD_DIR/audit.txt" | sed 's/^/    /'
    if [ $audit_rc -eq 1 ]; then
        die "colour audit failed (full report: $BUILD_DIR/audit.txt). Set SKIP_AUDIT=1 to bypass."
    fi
    [ $audit_rc -eq 2 ] && log "colour audit skipped (reference resources missing)"
fi

log "aapt2 compile"
"$AAPT2" compile --dir "$PROJECT_DIR/src/main/res" -o "$BUILD_DIR/compiled.zip"

log "aapt2 link"
STABLE_IDS="$PROJECT_DIR/stable-ids.txt"
LINK_ARGS=(
    -o "$BUILD_DIR/unsigned.apk"
    -I "$ANDROID_JAR"
    -I "$POWERAMP_RES"
    --manifest "$PROJECT_DIR/src/main/AndroidManifest.xml"
    -R "$BUILD_DIR/compiled.zip"
    --java "$BUILD_DIR/gen"
    --min-sdk-version 21
    --target-sdk-version 29
    --package-id 0x80
    --auto-add-overlay
)
if [ -f "$STABLE_IDS" ]; then
    LINK_ARGS+=(--stable-ids "$STABLE_IDS")
fi
LINK_ARGS+=(--emit-ids "$STABLE_IDS")
"$AAPT2" link "${LINK_ARGS[@]}"

log "javac"
javac -nowarn -source 8 -target 8 -bootclasspath "$ANDROID_JAR" \
    -d "$BUILD_DIR/classes" \
    $(find "$BUILD_DIR/gen" "$PROJECT_DIR/src/main/java" -name '*.java')

log "dex"
if [ "$(basename "$DX")" = "d8" ]; then
    mkdir -p "$BUILD_DIR/dex"
    "$DX" --min-api 21 --lib "$ANDROID_JAR" --output "$BUILD_DIR/dex" \
        $(find "$BUILD_DIR/classes" -name '*.class')
    mv -f "$BUILD_DIR/dex/classes.dex" "$BUILD_DIR/classes.dex"
else
    "$DX" --dex --output="$BUILD_DIR/classes.dex" "$BUILD_DIR/classes"
fi

log "package"
cp "$BUILD_DIR/unsigned.apk" "$BUILD_DIR/unaligned.apk"
(cd "$BUILD_DIR" && zip -q -j unaligned.apk classes.dex)
"$ZIPALIGN" -f -p 4 "$BUILD_DIR/unaligned.apk" "$BUILD_DIR/aligned.apk"

# ------------------------------------------------------------------- sign ------
mkdir -p "$(dirname "$KEYSTORE")"
if [ ! -f "$KEYSTORE" ]; then
    log "creating throwaway signing key $KEYSTORE"
    keytool -genkeypair -keystore "$KEYSTORE" -storepass "$KS_PASS" -keypass "$KEY_PASS" \
        -alias "$KS_ALIAS" -keyalg RSA -keysize 2048 -validity 10000 \
        -dname "CN=White Ink Poweramp Skin, O=White Ink, C=VN" >/dev/null 2>&1
fi

OUT="${OUT_APK:-$DIST_DIR/WhiteInk-1.4.apk}"
log "apksigner sign"
"$APKSIGNER" sign --ks "$KEYSTORE" --ks-key-alias "$KS_ALIAS" \
    --ks-pass "pass:$KS_PASS" --key-pass "pass:$KEY_PASS" \
    --out "$OUT" "$BUILD_DIR/aligned.apk"

"$APKSIGNER" verify --print-certs "$OUT" | sed 's/^/    /'

log "built $OUT"
"$AAPT2" dump badging "$OUT" | head -3 | sed 's/^/    /'
