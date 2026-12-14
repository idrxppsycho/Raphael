#!/bin/bash
# Double-click this file to start Raphael.
# It uses the prepared copy next to it, on this Mac, with your server address.
cd "$(dirname "$0")" || exit 1

if [ ! -f canonraph-macOS-ready.py ]; then
  echo "I cannot find canonraph-macOS-ready.py in this folder."
  echo "Make it first: python3 tools/prepare-app.py canonraph-macOS.py --url https://your-server"
  read -r -p "Press Return to close this window. " _
  exit 1
fi

# The app's port, read from the app itself so the two cannot drift apart.
PORT=$(sed -n 's/^PORT, MODEL, OLLAMA = \([0-9][0-9]*\),.*/\1/p' canonraph-macOS-ready.py | head -1)
[ -n "$PORT" ] || PORT=17755

# Only a listening Raphael counts, and only if its own name is in the command.
# A browser tab talking to the app is not the app.
for p in "$PORT" 17655; do
  pid=$(lsof -ti tcp:"$p" -sTCP:LISTEN 2>/dev/null | head -1)
  [ -n "$pid" ] || continue
  ps -p "$pid" -o command= 2>/dev/null | grep -qiE "raphael|canonraph" || continue
  if [ "$p" = "$PORT" ]; then
    echo "An older Raphael is still running. It must stop before the new one starts."
    read -r -p "Stop it now? Type y and press Return: " answer
    case "$answer" in
      y|Y)
        kill "$pid" 2>/dev/null
        sleep 1
        echo "Stopped. If its window is still open, press Cmd + R in it later."
        ;;
      *)
        echo "Nothing stopped. Close the old Raphael window, then open this file again."
        read -r -p "Press Return to close this window. " _
        exit 1
        ;;
    esac
  else
    # The old address. A Raphael there is the old copy, so it stops.
    kill "$pid" 2>/dev/null && echo "Stopped an old Raphael on port $p."
  fi
done

exec python3 canonraph-macOS-ready.py --no-ollama
