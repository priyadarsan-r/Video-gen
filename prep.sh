#!/usr/bin/env bash
# Voices, soundtrack, portraits and phone screens: everything the 3D renders and the edit need first.
set -euo pipefail
cd "$(dirname "$0")"; EP=ep01; MODELS="${MODELS:-models}"; PY="${PY:-python3}"; mkdir -p "$MODELS" build out
BASE=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s "$MODELS/$f" ] || { curl -fL --retry 3 -o "$MODELS/$f.part" "$BASE/$f"; mv "$MODELS/$f.part" "$MODELS/$f"; }; done
( $PY src/voices.py "episodes/$EP.json" build "$MODELS"; $PY src/audio.py "episodes/$EP.json" build ) & v=$!
for w in dad leo; do [ -s build/$w.png ] || $PY -W ignore src/portrait.py $w build/$w.png 14 > build/portrait_$w.log 2>&1; done
wait $v
node src/screens.mjs
