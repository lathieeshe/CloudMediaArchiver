#!/bin/bash
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null; then
  echo "Install Python from https://www.python.org/downloads/ and try again."
  read -r -p "Press Enter to close: " _
  exit 1
fi
python3 download.py
read -r -p "Press Enter to close: " _
