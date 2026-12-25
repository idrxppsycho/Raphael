#!/usr/bin/env bash
# Turns Raphael-macOS.py into Raphael.app and Raphael.dmg
#
#   bash packaging/build-macos.sh --model-url https://your-server
#
# Options:
#   --source <file>      use this file instead of finding it next to this folder
#   --model-url <url>    point the app at your online server before packing it
#   --out <folder>       where to put the apps (default: dist)
#   --version <text>     the version the app shows (default: 1.0.0)
#   --identity <name>    sign the app and the dmg ("Developer ID Application: ...")
#   --notary-profile <n> notarize and staple the dmg (xcrun notarytool profile)
#
# Without --identity the build still works, but other Macs will warn.
# Needs Python 3 and internet once, to install PyInstaller. All of it stays in a
# private .build-venv folder, so your system Python is never touched.

set -euo pipefail

SOURCE=""
OUT="dist"
MODEL_URL=""
VERSION="1.0.0"
VSTRIP=""
IDENTITY="${RAPHAEL_MAC_IDENTITY:-}"
NOTARY="${RAPHAEL_NOTARY_PROFILE:-}"

while [ $# -gt 0 ]; do
  case "$1" in
    --source)    SOURCE="${2:-}"; shift 2 ;;
    --model-url) MODEL_URL="${2:-}"; shift 2 ;;
    --out)       OUT="${2:-}"; shift 2 ;;
    --version)   VERSION="${2:-}"; shift 2 ;;
    --identity)  IDENTITY="${2:-}"; shift 2 ;;
    --notary-profile) NOTARY="${2:-}"; shift 2 ;;
    -h|--help)   sed -n '2,17p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed to build. Install it from https://www.python.org/downloads/" >&2
  exit 1
fi

# Check the signing setup first: a typo here would otherwise waste the whole build.
ENT_FILE="packaging/macos-entitlements.plist"
SIGN_ARGS=()
if [ -n "$IDENTITY" ]; then
  CHECK_ARGS=(--check --identity "$IDENTITY")
  if [ -n "$NOTARY" ]; then CHECK_ARGS+=(--notary-profile "$NOTARY"); fi
  bash packaging/sign-macos.sh "${CHECK_ARGS[@]}"
  # PyInstaller signs every file inside the app, which notarization needs.
  SIGN_ARGS=(--codesign-identity "$IDENTITY")
  if [ -f "$ENT_FILE" ]; then SIGN_ARGS+=(--osx-entitlements-file "$ENT_FILE"); fi
fi

# Find the app. Both the old and the new file names work.
if [ -z "$SOURCE" ]; then
  for name in "Raphael-macOS.py" "canonraph-macOS.py" \
              "Raphael-macOS-ready.py" "canonraph-macOS-ready.py"; do
    if [ -f "$name" ]; then SOURCE="$name"; break; fi
  done
fi
if [ ! -f "${SOURCE:-}" ]; then
  echo "I cannot find the app script. Put Raphael-macOS.py (or canonraph-macOS.py) in the folder above this script, or pass --source <path>." >&2
  exit 1
fi

# Prepare the app before packing it. The screens always change; the address
# changes only when you give one. With no address, use the one this Mac used
# before (the ready file), then the known server, so a normal build never ships
# an app pointed at localhost.
if [ -z "$MODEL_URL" ] && [ -f "canonraph-macOS-ready.py" ]; then
  SAVED=$(sed -n "s/.*backend: '[a-z]*', model: '[^']*', url: '\([^']*\)'.*/\1/p" canonraph-macOS-ready.py | head -1)
  case "$SAVED" in
    http://localhost*|http://127.*|"") ;;
    http://*|https://*)
      MODEL_URL="$SAVED"
      echo "No --model-url given. Using the saved address: $MODEL_URL" ;;
  esac
fi
if [ -z "$MODEL_URL" ]; then
  MODEL_URL="${RAPHAEL_URL:-https://raphael-host.onrender.com}"
  echo "No --model-url given. Using $MODEL_URL"
fi
case "$MODEL_URL" in
  http://*|https://*) ;;
  *) echo "The model address must start with http:// or https://" >&2; exit 1 ;;
esac
echo "Preparing the app for $MODEL_URL ..."
SOURCE="$(python3 tools/prepare-app.py "$SOURCE" --url "$MODEL_URL" --version "$VERSION" --print-output)"
if [ ! -f "${SOURCE:-}" ]; then
  echo "prepare-app.py did not produce a file. The app was not built." >&2
  exit 1
fi

# Never ship an app that still looks for a model on the local machine.
if grep -q "url: 'http://localhost" "$SOURCE"; then
  echo "" >&2
  echo "WARNING: this app still points at a local server (localhost:11434)." >&2
  echo "Users get no answer until they type an address in Settings. Build again with:" >&2
  echo "  --model-url https://your-server" >&2
  echo "" >&2
fi

# A private Python folder, so the tool never fights with the system Python.
VENV=".build-venv"
if [ ! -x "$VENV/bin/python" ]; then
  echo "Making a private build folder (once)..."
  python3 -m venv "$VENV"
fi
echo "Installing PyInstaller in it (once)..."
"$VENV/bin/python" -m pip install --quiet --upgrade pip pyinstaller

rm -rf build "$OUT"
mkdir -p "$OUT"

ICON_ARGS=""
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [ -f "$ROOT_DIR/Raphael.icns" ]; then
  ICON_ARGS="--icon $ROOT_DIR/Raphael.icns"
fi

# --windowed makes a real Mac app bundle. The app opens the assistant in the
# browser and keeps running until you quit it from the Dock.
"$VENV/bin/python" -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name Raphael \
  --osx-bundle-identifier com.raphael.assistant \
  ${ICON_ARGS:+$ICON_ARGS} \
  ${SIGN_ARGS[@]+"${SIGN_ARGS[@]}"} \
  --distpath "$OUT" \
  --workpath build \
  --specpath build \
  "$SOURCE"

if [ ! -d "$OUT/Raphael.app" ]; then
  echo "The build did not produce $OUT/Raphael.app" >&2
  exit 1
fi

# Finder, Get Info and the Dock should show the same number as Settings.
VSTRIP="${VERSION#v}"
PLIST="$OUT/Raphael.app/Contents/Info.plist"
if [ -f "$PLIST" ]; then
  /usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VSTRIP" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleShortVersionString string $VSTRIP" "$PLIST"
  /usr/libexec/PlistBuddy -c "Set :CFBundleVersion $VSTRIP" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleVersion string $VSTRIP" "$PLIST"
  # A hardened app without these strings gets error -1743 from AppleScript,
  # and macOS shows no message when the microphone is asked for.
  add_str() {
    /usr/libexec/PlistBuddy -c "Set :$1 $2" "$PLIST" 2>/dev/null \
      || /usr/libexec/PlistBuddy -c "Add :$1 string $2" "$PLIST"
  }
  add_str NSAppleEventsUsageDescription "Raphael uses AppleScript to set the volume, control apps and read your calendar when you ask."
  add_str NSMicrophoneUsageDescription "Raphael listens only after you tap the mic or say the wake word."
  add_str CFBundleDisplayName "Raphael"
  add_str LSApplicationCategoryType "public.app-category.productivity"
  add_str LSMinimumSystemVersion "11.0"
  add_str NSDesktopFolderUsageDescription "Raphael opens and organizes files on your Desktop when you ask."
  add_str NSDocumentsFolderUsageDescription "Raphael finds and organizes files in your Documents when you ask."
  add_str NSDownloadsFolderUsageDescription "Raphael tidies your Downloads folder when you ask."
  add_str NSCalendarsUsageDescription "Raphael reads your calendar for today when you ask what is on it."
  /usr/libexec/PlistBuddy -c "Set :NSHighResolutionCapable true" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :NSHighResolutionCapable bool true" "$PLIST"
fi

xattr -cr "$OUT/Raphael.app" >/dev/null 2>&1 || true

# Sign the app before it goes into the disk image, so the copy inside is signed.
if [ -n "$IDENTITY" ]; then
  bash packaging/sign-macos.sh --app "$OUT/Raphael.app" --identity "$IDENTITY"
else
  # The plist edit above breaks the signature PyInstaller made. Re-sign it ad-hoc,
  # so the local copy is valid. Gatekeeper still calls it unsigned.
  codesign --force --sign - "$OUT/Raphael.app" >/dev/null 2>&1 || true
  echo "Not signed. Add --identity \"Developer ID Application: ...\" to sign it."
fi

# The window a friend sees: a picture that says "Drag Raphael into Applications",
# the app on its left, the Applications folder on its right. The app goes in
# first, then the link, then the picture.
STAGE="$OUT/.dmg-stage"
cleanup_dmg() {
  rm -rf "$STAGE" "$OUT/Raphael-rw.dmg" "$OUT/.dmg-base.png"
}
trap cleanup_dmg EXIT
rm -rf "$STAGE" "$OUT/Raphael.dmg"
mkdir -p "$STAGE/.background"
ditto "$OUT/Raphael.app" "$STAGE/Raphael.app"
ln -s /Applications "$STAGE/Applications"

# The picture: 520 x 260, matching the window. Icon spots: app (150,160),
# Applications (320,160), so the arrow runs between them.
python3 - "$STAGE/.background/background.png" <<'PY'
import struct, sys, zlib
w, h = 520, 260
rows = []
for y in range(h):
    row = bytearray(b"\x00")
    for x in range(w):
        # A soft gold wash, brighter in the middle, so text stays readable.
        t = 1 - min(1.0, ((x - 260) ** 2 + (y - 130) ** 2) ** 0.5 / 340.0)
        r = 250 - int(6 * t)
        g = 247 - int(5 * t)
        b = 240 - int(6 * t)
        if 182 <= x <= 240 and 156 <= y <= 164:
            r, g, b = 176, 132, 44        # a thin arrow line
        if 220 <= x <= 240 and 144 <= y <= 176:
            if abs(160 - y) <= (240 - x) * 0.7:
                r, g, b = 176, 132, 44    # the arrow head
        row += bytes((r, g, b))
    rows.append(bytes(row))
raw = b"".join(rows)
def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data +
            struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
open(sys.argv[1], "wb").write(png)
PY

hdiutil create \
  -volname "Raphael" \
  -srcfolder "$STAGE" \
  -format UDRW \
  "$OUT/Raphael-rw.dmg" >/dev/null

MOUNT=$(hdiutil attach "$OUT/Raphael-rw.dmg" -nobrowse -noautoopen | grep -o '/Volumes/.*' | tail -1)
if [ -z "$MOUNT" ] || [ ! -d "$MOUNT" ]; then
  echo "The disk image did not open, so the layout could not be set." >&2
  exit 1
fi

# Finder writes the real settings. The words sit in the picture, so no text file
# is placed on the window: an extra file would only confuse a friend.
osascript <<'APPLESCRIPT' || echo "Could not set the window layout. The image still works."
tell application "Finder"
  tell disk "Raphael"
    open
    set current view of container window to icon view
    set toolbar visible of container window to false
    set statusbar visible of container window to false
    set the bounds of container window to {120, 120, 640, 380}
    set opts to the icon view options of container window
    set arrangement of opts to not arranged
    set icon size of opts to 128
    set text size of opts to 13
    set background picture of opts to file ".background:background.png"
    set position of item "Raphael.app" of container window to {150, 160}
    set position of item "Applications" of container window to {320, 160}
    update without registering applications
    delay 1
    close
  end tell
end tell
APPLESCRIPT

sync
sleep 1
hdiutil detach "$MOUNT" >/dev/null 2>&1 || hdiutil detach "$MOUNT" -force >/dev/null 2>&1 || true

# Read-only, compressed, and the last step, so the layout is inside.
hdiutil convert "$OUT/Raphael-rw.dmg" -format UDZO -o "$OUT/Raphael.dmg" >/dev/null
rm -rf "$OUT/Raphael-rw.dmg" "$STAGE"

# Check the finished image the way a friend opens it: mount it, ask Finder what
# it holds and where the two icons sit, then close it. A stop here is a warning:
# the image still works, but look at it before you send it.
FINAL=$(hdiutil attach "$OUT/Raphael.dmg" -nobrowse -noautoopen 2>/dev/null | grep -o '/Volumes/.*' | tail -1)
if [ -z "$FINAL" ] || [ ! -d "$FINAL" ]; then
  echo "The finished disk image did not open, so it cannot be checked." >&2
  exit 1
fi
sleep 2
LAYOUT=$(osascript <<'CHECKER' 2>/dev/null || true
tell application "Finder"
  tell disk "Raphael"
    set names to name of every item
    set appSpot to position of item "Raphael.app"
    set linkSpot to position of item "Applications"
  end tell
end tell
return (names as string) & "|" & ((item 1 of appSpot) as string) & "," & ((item 2 of appSpot) as string) & "|" & ((item 1 of linkSpot) as string) & "," & ((item 2 of linkSpot) as string)
CHECKER
)
osascript -e 'tell application "Finder" to close (every window whose name is "Raphael")' >/dev/null 2>&1 || true
hdiutil detach "$FINAL" >/dev/null 2>&1 || hdiutil detach "$FINAL" -force >/dev/null 2>&1 || true

case "$LAYOUT" in
  *"|150,160|320,160")
    echo "The window is ready: app at 150,160, Applications at 320,160." ;;
  "")
    echo "Finder did not answer. Open the DMG once and check the window before you send it." ;;
  *)
    echo "The window reads '$LAYOUT' instead of 150,160 and 320,160."
    echo "Open the DMG once and move the icons onto the arrow if they are wrong." ;;
esac



echo ""
echo "Done: $OUT/Raphael.app"
echo "Done: $OUT/Raphael.dmg"
echo ""
if [ -n "$IDENTITY" ] && [ -n "$NOTARY" ]; then
  echo "Signed and notarized. Any Mac should open it without a warning."
elif [ -n "$IDENTITY" ]; then
  echo "Signed, but not notarized. macOS may still warn. Add --notary-profile."
else
  echo "The first time you open Raphael, macOS may say it cannot check the app."
  echo "Right-click the app and choose Open, or run:"
  echo "  xattr -dr com.apple.quarantine /Applications/Raphael.app"
  echo "To remove that warning for everyone, sign and notarize (see README)."
fi
