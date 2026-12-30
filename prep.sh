#!/usr/bin/env bash
# From script to everything the drawing and the edit need: checks, voices, timing, sound, phone screens.   ./prep.sh series/wrong-number/ep02.json
set -euo pipefail
cd "$(dirname "$0")"; F="$1"; MODELS="${MODELS:-models}"; PY="${PY:-python3}"; mkdir -p "$MODELS" build out
BASE=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s "$MODELS/$f" ] || { curl -fL --retry 3 -o "$MODELS/$f.part" "$BASE/$f"; mv "$MODELS/$f.part" "$MODELS/$f"; }; done
$PY src/compile.py "$F" plan; $PY src/voices.py "$MODELS"; $PY src/compile.py "$F" time; $PY src/audio.py
P=$($PY -c "import json;print(*['pic_'+n for n in json.load(open('build/ep.json'))['portraits']])"); [ -z "$P" ] || node src/anime.mjs build/pic --w 900 $P; $PY src/portraits.py; node src/screens.mjs
