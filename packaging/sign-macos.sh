#!/usr/bin/env bash
# Signs Raphael.app or Raphael.dmg, and can notarize the DMG with Apple.
#
#   bash packaging/sign-macos.sh --app dist/Raphael.app \
#     --identity "Developer ID Application: Your Name (TEAMID)"
#
#   bash packaging/sign-macos.sh --dmg dist/Raphael.dmg \
#     --identity "Developer ID Application: Your Name (TEAMID)" \
#     --notary-profile raphael-notary
#
# Options:
#   --app <path>             the .app to sign
#   --dmg <path>             the .dmg to sign, and to notarize with a profile
#   --identity <name>        the exact name from: security find-identity -v -p codesigning
#   --notary-profile <name>  a profile made with: xcrun notarytool store-credentials
#   --entitlements <file>    default: packaging/macos-entitlements.plist
#   --check                  only report whether the tools and identity are ready
#   -h, --help               this text
#
# Needs the Xcode command line tools. Your Apple password is never stored here.

set -euo pipefail

APP=""
DMG=""
IDENTITY="${RAPHAEL_MAC_IDENTITY:-}"
PROFILE="${RAPHAEL_NOTARY_PROFILE:-}"
ENT="packaging/macos-entitlements.plist"
CHECK=0

while [ $# -gt 0 ]; do
  case "$1" in
    --app)            APP="${2:-}"; shift 2 ;;
    --dmg)            DMG="${2:-}"; shift 2 ;;
    --identity)       IDENTITY="${2:-}"; shift 2 ;;
    --notary-profile) PROFILE="${2:-}"; shift 2 ;;
    --entitlements)   ENT="${2:-}"; shift 2 ;;
    --check)          CHECK=1; shift ;;
    -h|--help)        sed -n '2,21p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

for tool in codesign security; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "$tool is missing. Install the Xcode command line tools: xcode-select --install" >&2
    exit 1
  fi
done

if [ -z "$IDENTITY" ]; then
  echo "No signing identity was given." >&2
  echo "Add --identity \"Developer ID Application: Your Name (TEAMID)\", or set RAPHAEL_MAC_IDENTITY." >&2
  echo "To see the names you have:" >&2
  echo "  security find-identity -v -p codesigning" >&2
  exit 1
fi

if ! security find-identity -v -p codesigning 2>/dev/null | grep -qF "$IDENTITY"; then
  echo "That signing identity is not in your keychain:" >&2
  echo "  $IDENTITY" >&2
  echo "" >&2
  echo "These are the ones you have:" >&2
  security find-identity -v -p codesigning 2>/dev/null | sed 's/^/  /' >&2
  echo "" >&2
  echo "Make a 'Developer ID Application' certificate at developer.apple.com," >&2
  echo "under Certificates, Identifiers and Profiles. Then double-click the .cer file." >&2
  exit 1
fi

if [ "$CHECK" = "1" ]; then
  echo "Ready: the signing tools are here and this identity is in your keychain."
  if [ -n "$PROFILE" ]; then
    if ! command -v xcrun >/dev/null 2>&1; then
      echo "xcrun is missing, so notarization cannot work. Run: xcode-select --install" >&2
      exit 1
    fi
    if xcrun notarytool history --keychain-profile "$PROFILE" >/dev/null 2>&1; then
      echo "Ready: the notary profile '$PROFILE' works."
    else
      echo "The notary profile '$PROFILE' does not work yet. Make it with:" >&2
      echo "  xcrun notarytool store-credentials $PROFILE --apple-id YOU@EXAMPLE.COM --team-id TEAMID --password APP-SPECIFIC-PASSWORD" >&2
      exit 1
    fi
  fi
  exit 0
fi

if [ -z "$APP" ] && [ -z "$DMG" ]; then
  echo "Give --app <path> or --dmg <path>. See --help." >&2
  exit 1
fi

if [ -n "$APP" ]; then
  if [ ! -d "$APP" ]; then
    echo "No app at $APP" >&2
    exit 1
  fi
  ENT_ARGS=()
  if [ -f "$ENT" ]; then
    ENT_ARGS=(--entitlements "$ENT")
  fi
  # --options runtime turns on the hardened runtime, which notarization needs.
  # No --deep: PyInstaller already signs the files inside the app, and --deep is
  # deprecated. Sign the bundle itself, so the Info.plist stays sealed.
  codesign --force --options runtime --timestamp "${ENT_ARGS[@]}" --sign "$IDENTITY" "$APP"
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
      echo "xcrun is missing, so notarization cannot run. Install the Xcode command line tools." >&2
      exit 1
    fi
    echo "Sending the disk image to Apple. This can take a few minutes..."
    xcrun notarytool submit "$DMG" --keychain-profile "$PROFILE" --wait
    xcrun stapler staple "$DMG"
    xcrun stapler validate "$DMG"
    echo "Notarized and stapled: $DMG"
  else
    echo "Not notarized. Add --notary-profile <name>, or macOS still warns on other Macs."
  fi
fi

echo ""
echo "Check the result with:"
if [ -n "$DMG" ]; then
  echo "  spctl -a -t open --context context:primary-signature -v \"$DMG\""
fi
if [ -n "$APP" ]; then
  echo "  spctl -a -vvv -t exec \"$APP\""
fi
