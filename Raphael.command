#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed to run Raphael from source. Install it from https://www.python.org/downloads/ or use Raphael.app."
  read -r -p "Press Return to close this window. " _
  exit 1
fi

# The newest Raphael wins. An installed app wins a tie with this folder, so it opens in its own window.
SRC_VER="$(python3 -c 'import raphael; print(raphael.__version__)' 2>/dev/null || echo 0.0.0)"
BEST_APP=""
BEST_VER="$SRC_VER"
ver_gt() {
  [ "$1" != "$2" ] || return 1
  [ "$(printf '%s\n%s\n' "$1" "$2" | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)" = "$1" ]
}
for app in "$HOME/Applications/Raphael.app" "/Applications/Raphael.app" "$PWD/dist/Raphael.app"; do
  [ -d "$app" ] || continue
  v="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$app/Contents/Info.plist" 2>/dev/null || true)"
  case "$v" in ''|*[!0-9.]*) continue ;; esac
  if ver_gt "$v" "$BEST_VER" || { [ -z "$BEST_APP" ] && [ "$v" = "$BEST_VER" ]; }; then
    BEST_VER="$v"
    BEST_APP="$app"
  fi
done

# An older Raphael holding the port must stop so the newest one can use it.
PORT="${RAPHAEL_PORT:-8765}"
pid="$(lsof -ti tcp:"$PORT" -sTCP:LISTEN 2>/dev/null | head -1 || true)"
if [ -n "$pid" ] && ps -p "$pid" -o command= 2>/dev/null | grep -qi "raphael"; then
  running="$(curl -s --max-time 1 "http://127.0.0.1:$PORT/api/version" 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin).get("version",""))' 2>/dev/null || true)"
  if [ -n "$running" ] && [ "$running" != "$BEST_VER" ]; then
    kill "$pid" 2>/dev/null || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.3
    done
  fi
fi

if [ -n "$BEST_APP" ] && [ "$#" -eq 0 ]; then
  open -n "$BEST_APP"
  exit 0
fi
exec python3 -m raphael "$@"
