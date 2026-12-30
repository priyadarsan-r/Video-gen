#!/usr/bin/env bash
# Renders every layer that is still missing. JOBS = workers (one processor thread each). SHARD=2/8 does only that share.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build/log; export PY="${PY:-python3}"; J="${JOBS:-$(nproc)}"; IFS=/ read -r K N <<< "${SHARD:-1/1}"
run() { set -- $1; $PY -W ignore src/shots.py "$@" --threads 1 > "build/log/$(echo "$*" | tr ' /' '__').log" 2>&1 || { echo "FAILED $*"; return 1; }; }
export -f run
# these two write the camera heights that the sets need
if [ ! -s build/eyes.json ]; then echo "s10 build/f/s10 0 1 1 --w 648 --n 12"; fi > build/first.txt
if [ ! -s build/eyes_a.json ]; then echo "call build/f/call 0 1 1 --w 648 --n 12"; fi >> build/first.txt
xargs -r -P2 -I{} bash -c 'run "{}"' < build/first.txt
[ -z "${FIRST:-}" ] || exit 0
rm -f build/f/*/*.tmp.png; $PY src/jobs.py | awk -v k="$K" -v n="$N" 'NR % n == k % n' > build/jobs.txt
xargs -r -P"$J" -I{} bash -c 'run "{}"' < build/jobs.txt
