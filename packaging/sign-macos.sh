#!/usr/bin/env bash
set -euo pipefail

APP=""
DMG=""
IDENTITY="${RAPHAEL_MAC_IDENTITY:-}"
PROFILE="${RAPHAEL_NOTARY_PROFILE:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/packaging/macos-entitlements.plist"
CHECK=0

usage() {
  cat <<'EOF'
Usage: bash packaging/sign-macos.sh [options]
  --app <path>             sign Raphael.app
  --dmg <path>             sign Raphael.dmg and notarize it with a profile
  --identity <name>        Developer ID Application identity
  --notary-profile <name>  xcrun notarytool keychain profile
  --entitlements <file>    entitlements plist
  --check                  check that signing tools and identity are ready
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="${2:-}"; shift 2 ;;
    --dmg) DMG="${2:-}"; shift 2 ;;
    --identity) IDENTITY="${2:-}"; shift 2 ;;
    --notary-profile) PROFILE="${2:-}"; shift 2 ;;
    --entitlements) ENT="${2:-}"; shift 2 ;;
    --check) CHECK=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
done

for tool in codesign security; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "$tool is missing. Install the Xcode command line tools: xcode-select --install" >&2
    exit 1
  fi
done

if [ -z "$IDENTITY" ]; then
  echo "No signing identity was given. Add --identity, or set RAPHAEL_MAC_IDENTITY." >&2
  echo "List yours with: security find-identity -v -p codesigning" >&2
  exit 1
fi

IDS="$(security find-identity -v -p codesigning 2>/dev/null || true)"
case "$IDS" in
  *"$IDENTITY"*) ;;
  *)
    echo "That signing identity is not in your keychain: $IDENTITY" >&2
    echo "$IDS" >&2
    exit 1
    ;;
esac

if [ "$CHECK" = "1" ]; then
  echo "Ready: the signing tools are here and this identity is in your keychain."
  if [ -n "$PROFILE" ]; then
    if ! command -v xcrun >/dev/null 2>&1; then
      echo "xcrun is missing. Install the Xcode command line tools." >&2
      exit 1
    fi
    if ! xcrun notarytool history --keychain-profile "$PROFILE" >/dev/null 2>&1; then
      echo "The notary profile '$PROFILE' does not work yet." >&2
      echo "Make it with: xcrun notarytool store-credentials $PROFILE --apple-id YOU@EXAMPLE.COM --team-id TEAMID --password APP-SPECIFIC-PASSWORD" >&2
      exit 1
    fi
    echo "Ready: the notary profile '$PROFILE' works."
  fi
  exit 0
fi

if [ -z "$APP" ] && [ -z "$DMG" ]; then
  echo "Give --app <path> or --dmg <path>." >&2
  exit 1
fi

if [ -n "$APP" ]; then
  if [ ! -d "$APP" ]; then
    echo "No app at $APP" >&2
    exit 1
  fi
  if [ -f "$ENT" ]; then
    codesign --force --options runtime --timestamp --entitlements "$ENT" --sign "$IDENTITY" "$APP"
  else
    codesign --force --options runtime --timestamp --sign "$IDENTITY" "$APP"
  fi
  codesign --verify --strict --verbose=2 "$APP"
  echo "Signed: $APP"
fi

if [ -n "$DMG" ]; then
  if [ ! -f "$DMG" ]; then
    echo "No dmg at $DMG" >&2
    exit 1
  fi
  codesign --force --timestamp --sign "$IDENTITY" "$DMG"
  echo "Signed: $DMG"
  if [ -n "$PROFILE" ]; then
    if ! command -v xcrun >/dev/null 2>&1; then
      echo "xcrun is missing. Install the Xcode command line tools." >&2
      exit 1
    fi
    echo "Sending the disk image to Apple for notarization..."
    xcrun notarytool submit "$DMG" --keychain-profile "$PROFILE" --wait
    xcrun stapler staple "$DMG"
    xcrun stapler validate "$DMG"
    echo "Notarized and stapled: $DMG"
  else
    echo "Not notarized. Add --notary-profile <name> to remove macOS warnings."
  fi
fi
