#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed to run Raphael from source. Install it from https://www.python.org/downloads/ or use Raphael.app."
  read -r -p "Press Return to close this window. " _
  exit 1
fi
exec python3 -m raphael "$@"
