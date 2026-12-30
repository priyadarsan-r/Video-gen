#!/usr/bin/env bash
# ./make.sh  ->  out/ep01.mp4   (about two hours on 4 processor cores; it can be stopped and started again)
set -euo pipefail
cd "$(dirname "$0")"; ./prep.sh; ./render.sh; ${PY:-python3} src/edit.py out/ep01.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact out/ep01.mp4
