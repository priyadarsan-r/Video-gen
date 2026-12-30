#!/usr/bin/env bash
# The whole video on one computer.
set -euo pipefail
cd "$(dirname "$0")"; ./prep.sh; node src/anime.mjs build/a; "${PY:-python3}" src/edit.py out/ep01.mp4
