#!/usr/bin/env bash
# One whole video on one computer.   ./make.sh series/wrong-number/ep02.json
set -euo pipefail
cd "$(dirname "$0")"; ./prep.sh "$1"; node src/anime.mjs build/a; "${PY:-python3}" src/edit.py "out/$(basename "$1" .json).mp4"
