#!/usr/bin/env bash
# Renders every layer that is still missing. JOBS = workers. SHARD=2/16 does only that share.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build/log; export PY="${PY:-python3}"; J="${JOBS:-$(nproc)}"; IFS=/ read -r K N <<< "${SHARD:-1/1}"
run() { set -- $1; t=$1; shift; s=$(date +%s); $PY -W ignore src/shots.py "$@" --threads "$t" > "build/log/$(echo "$*" | tr ' /' '__').log" 2>&1 || { echo "FAILED $*"; tail -5 "build/log/$(echo "$*" | tr ' /' '__').log"; return 1; }; echo "$(( $(date +%s) - s ))s x$t  $*"; }
export -f run
rm -f build/f/*/*.tmp.png; $PY src/jobs.py "$K" "$N" > "build/jobs_$K.txt"
{ grep '^4' "build/jobs_$K.txt" || true; } | xargs -r -P1 -I{} bash -c 'run "{}"'       # stills use the whole machine, one at a time
{ grep '^1' "build/jobs_$K.txt" || true; } | xargs -r -P"$J" -I{} bash -c 'run "{}"'    # moving layers: one processor each
