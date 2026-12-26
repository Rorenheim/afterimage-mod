#!/bin/bash
# Linux: ./install.sh [game folder]   Uses its own Python environment beside this file, nothing is installed system-wide.
D="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; V="$D/.venv"
if [ ! -x "$V/bin/python" ] || ! "$V/bin/python" -c 'import numpy,scipy,numba,PIL' 2>/dev/null; then
  echo "Preparing Python (one time, downloads about 150 MB) ..."
  "${PYTHON:-python3}" -m venv "$V" && "$V/bin/pip" install -q -r "$D/installer/requirements.txt" || { echo "Could not prepare Python. Python 3.10 or newer with venv is needed."; exit 1; }
fi
exec "$V/bin/python" "$D/installer/afterimage.py" "$@"
