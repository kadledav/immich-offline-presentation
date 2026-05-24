#!/bin/bash
# Double-click this file in Finder to run download_album.py.
# It runs in the directory this file lives in, so it picks up the local
# .env and writes to ./downloads/ next to download_album.py.

cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is not installed."
  echo "Install Xcode Command Line Tools with:  xcode-select --install"
  echo
  read -r -p "Press Enter to close… "
  exit 1
fi

python3 download_album.py
# download_album.py handles its own end-of-run "Press Enter to close…" pause.
