#!/bin/bash
# Double-click to start Shannon. The first time, it sets itself up. Say "stop listening" or close this window to turn it off.
cd "$(dirname "$0")" || exit 1
printf '\033]1;Shannon\007'

if [ ! -x .venv/bin/python ]; then
  echo "Setting Shannon up. This takes a few minutes, just this once."
  found=""
  for python in python3.13 python3.12 python3.11 python3.10 python3 /usr/bin/python3; do
    if "$python" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then found="$python"; break; fi
  done
  if [ -z "$found" ]; then
    echo "Shannon needs Python 3.9 or newer. If your Mac just offered to install its developer tools, say yes: Python comes with them."
    echo "Otherwise get it from python.org/downloads. Then open this again."
    exit 1
  fi
  if ! "$found" -m venv .venv || ! .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt; then
    echo "That didn't work. What went wrong is just above. Fix that, then open this again."
    rm -rf .venv
    exit 1
  fi
fi

quick=0
while .venv/bin/python -W "ignore:resource_tracker" voice.py "$@"; [ $? -ne 0 ]; do
  if [ $((SECONDS - ${began:-0})) -lt 60 ]; then quick=$((quick + 1)); else quick=1; fi
  began=$SECONDS
  if [ $quick -ge 3 ]; then
    echo "Shannon keeps stopping, so I'm leaving it off. Show Claude what it says above."
    break
  fi
  echo "Shannon stopped by itself, so I'm starting it again."
  sleep 2
done
