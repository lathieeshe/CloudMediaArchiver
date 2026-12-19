#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
find_python() {
  for candidate in python3.13 python3 python3.14 python3.12 python3.11; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; assert sys.version_info >= (3,11)' >/dev/null 2>&1; then
      PYTHON="$(command -v "$candidate")"; return 0
    fi
  done
  return 1
}
if ! find_python; then
  echo "CloudMediaArchiver needs Python 3.11 or newer."
  read -r -p "Install Python 3.13 now? [Y/n]: " answer
  case "$answer" in ""|y|Y|yes|YES) ;; *) exit 1;; esac
  if ! command -v brew >/dev/null 2>&1; then
    echo "Python installation requires Homebrew."
    read -r -p "Install Homebrew from its official repository? [Y/n]: " answer
    case "$answer" in ""|y|Y|yes|YES) ;; *) exit 1;; esac
    installer="$(mktemp)" || exit 1
    if ! curl --fail --location --silent --show-error https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh -o "$installer" || ! /bin/bash "$installer"; then
      rm -f "$installer"; echo "Homebrew setup failed. Visit https://brew.sh/"; read -r; exit 1
    fi
    rm -f "$installer"
  fi
  if ! brew install python@3.13; then echo "Python installation failed."; read -r; exit 1; fi
  export PATH="$(brew --prefix python@3.13)/bin:$PATH"
  if ! find_python; then echo "Python not visible yet. Reopen this launcher."; read -r; exit 1; fi
fi
"$PYTHON" download.py
read -r -p "Press Enter to close: " _
