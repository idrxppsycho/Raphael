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
#
# Needs Python 3 and internet once, to install PyInstaller. All of it stays in a
# private .build-venv folder, so your system Python is never touched.

set -euo pipefail

SOURCE=""
OUT="dist"
MODEL_URL=""
VERSION="1.0.0"
VSTRIP=""

while [ $# -gt 0 ]; do
  case "$1" in
    --source)    SOURCE="${2:-}"; shift 2 ;;
    --model-url) MODEL_URL="${2:-}"; shift 2 ;;
    --out)       OUT="${2:-}"; shift 2 ;;
    --version)   VERSION="${2:-}"; shift 2 ;;
    -h|--help)   sed -n '2,14p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed to build. Install it from https://www.python.org/downloads/" >&2
  exit 1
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
# changes only when you give one.
if [ -n "$MODEL_URL" ]; then
  case "$MODEL_URL" in
    http://*|https://*) ;;
    *) echo "The model address must start with http:// or https://" >&2; exit 1 ;;
  esac
  echo "Preparing the app for $MODEL_URL ..."
  SOURCE="$(python3 tools/prepare-app.py "$SOURCE" --url "$MODEL_URL" --version "$VERSION" --print-output)"
else
  echo "Preparing the app ..."
  SOURCE="$(python3 tools/prepare-app.py "$SOURCE" --version "$VERSION" --print-output)"
fi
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
if [ -f "Raphael.icns" ]; then
  ICON_ARGS="--icon Raphael.icns"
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
fi

hdiutil create \
  -volname "Raphael" \
  -srcfolder "$OUT/Raphael.app" \
  -ov -format UDZO \
  "$OUT/Raphael.dmg" >/dev/null

echo ""
echo "Done: $OUT/Raphael.app"
echo "Done: $OUT/Raphael.dmg"
echo ""
echo "The first time you open Raphael, macOS may say it cannot check the app."
echo "Right-click the app and choose Open, or run:"
echo "  xattr -dr com.apple.quarantine /Applications/Raphael.app"
echo "To remove that warning for everyone, you need a paid Apple Developer account."
