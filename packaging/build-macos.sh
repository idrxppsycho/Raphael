#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="2.1.0"
OUT="dist"
IDENTITY="${RAPHAEL_MAC_IDENTITY:-}"
NOTARY="${RAPHAEL_NOTARY_PROFILE:-}"

usage() {
  cat <<'EOF'
Usage: bash packaging/build-macos.sh [options]
  --version <text>         version shown in the app (default: 2.1.0)
  --out <folder>           output folder (default: dist)
  --identity <name>        Developer ID Application identity for signing
  --notary-profile <name>  xcrun notarytool keychain profile
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:-}"; shift 2 ;;
    --out) OUT="${2:-}"; shift 2 ;;
    --identity) IDENTITY="${2:-}"; shift 2 ;;
    --notary-profile) NOTARY="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
done

if [ -z "$VERSION" ] || [ -z "$OUT" ]; then
  echo "Version and output folder cannot be empty." >&2
  exit 1
fi
if [ -n "$NOTARY" ] && [ -z "$IDENTITY" ]; then
  echo "--notary-profile needs --identity." >&2
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed to build. Install it from https://www.python.org/downloads/" >&2
  exit 1
fi
if [ ! -d "raphael/ui" ]; then
  echo "Missing raphael/ui." >&2
  exit 1
fi
if [ ! -f "packaging/raphael_entry.py" ]; then
  echo "Missing packaging/raphael_entry.py." >&2
  exit 1
fi

VSTRIP="${VERSION#v}"

if [ -n "$IDENTITY" ]; then
  if [ -n "$NOTARY" ]; then
    bash packaging/sign-macos.sh --check --identity "$IDENTITY" --notary-profile "$NOTARY"
  else
    bash packaging/sign-macos.sh --check --identity "$IDENTITY"
  fi
fi

VENV=".build-venv"
if [ ! -x "$VENV/bin/python" ]; then
  echo "Making a private build folder (once)..."
  python3 -m venv "$VENV"
fi
echo "Installing PyInstaller, pywebview and certifi..."
"$VENV/bin/python" -m pip install --quiet --upgrade pip pyinstaller pywebview certifi

rm -rf build "$OUT/Raphael.app" "$OUT/Raphael.dmg"
mkdir -p "$OUT" build

PY_ARGS=(
  --noconfirm
  --clean
  --windowed
  --name Raphael
  --osx-bundle-identifier com.raphael.assistant
  --paths "$ROOT"
  --collect-submodules raphael
  --collect-all webview
  --hidden-import webview.platforms.cocoa
  --collect-data certifi
  --add-data "$ROOT/raphael/ui:raphael/ui"
  --distpath "$OUT"
  --workpath build
  --specpath build
)
if [ -f "$ROOT/Raphael.icns" ]; then
  PY_ARGS+=(--icon "$ROOT/Raphael.icns")
fi
if [ -d "$ROOT/models" ]; then
  PY_ARGS+=(--add-data "$ROOT/models:models")
fi
if [ -n "$IDENTITY" ]; then
  PY_ARGS+=(--codesign-identity "$IDENTITY" --osx-entitlements-file "$ROOT/packaging/macos-entitlements.plist")
fi

echo "Building Raphael.app ..."
"$VENV/bin/python" -m PyInstaller "${PY_ARGS[@]}" "$ROOT/packaging/raphael_entry.py"

APP="$OUT/Raphael.app"
if [ ! -d "$APP" ]; then
  echo "The build did not produce $APP." >&2
  exit 1
fi

PLIST="$APP/Contents/Info.plist"
if [ -f "$PLIST" ]; then
  /usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VSTRIP" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleShortVersionString string $VSTRIP" "$PLIST"
  /usr/libexec/PlistBuddy -c "Set :CFBundleVersion $VSTRIP" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleVersion string $VSTRIP" "$PLIST"
  for pair in \
    "NSMicrophoneUsageDescription|Raphael uses the microphone when you talk to it." \
    "NSAppleEventsUsageDescription|Raphael uses AppleScript to control apps and system sound."; do
    key="${pair%%|*}"
    value="${pair#*|}"
    /usr/libexec/PlistBuddy -c "Set :$key $value" "$PLIST" 2>/dev/null \
      || /usr/libexec/PlistBuddy -c "Add :$key string $value" "$PLIST"
  done
  # The app window loads the HUD from Raphael's own local server.
  /usr/libexec/PlistBuddy -c "Add :NSAppTransportSecurity dict" "$PLIST" 2>/dev/null || true
  /usr/libexec/PlistBuddy -c "Add :NSAppTransportSecurity:NSAllowsLocalNetworking bool true" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Set :NSAppTransportSecurity:NSAllowsLocalNetworking true" "$PLIST"
fi

if [ -n "$IDENTITY" ]; then
  bash packaging/sign-macos.sh --app "$APP" --identity "$IDENTITY" --entitlements packaging/macos-entitlements.plist
else
  codesign --force --sign - "$APP" >/dev/null 2>&1 || true
fi

STAGE="$(mktemp -d "${TMPDIR:-/tmp}/raphael-dmg.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT
ditto "$APP" "$STAGE/Raphael.app"
ln -s /Applications "$STAGE/Applications"

echo "Building Raphael.dmg ..."
hdiutil create -volname "Raphael" -srcfolder "$STAGE" -ov -format UDZO "$OUT/Raphael.dmg" >/dev/null
if [ ! -f "$OUT/Raphael.dmg" ]; then
  echo "The build did not produce $OUT/Raphael.dmg." >&2
  exit 1
fi

if [ -n "$IDENTITY" ]; then
  if [ -n "$NOTARY" ]; then
    bash packaging/sign-macos.sh --dmg "$OUT/Raphael.dmg" --identity "$IDENTITY" --notary-profile "$NOTARY"
  else
    bash packaging/sign-macos.sh --dmg "$OUT/Raphael.dmg" --identity "$IDENTITY"
  fi
fi

echo "Done: $APP"
echo "Done: $OUT/Raphael.dmg"
if [ -z "$IDENTITY" ]; then
  echo "Unsigned build: sign with --identity and --notary-profile to remove macOS warnings."
elif [ -z "$NOTARY" ]; then
  echo "Signed but not notarized: macOS may still warn on other Macs."
fi
