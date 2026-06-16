#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT/.uv-cache}"
export PYTHONPATH="$ROOT/src:$ROOT/cython"

EVENTS="${EVENTS:-200000}"
REPEATS="${REPEATS:-5}"
WARMUPS="${WARMUPS:-1}"
OUTPUT="${OUTPUT:-$ROOT/benchmarks/results/replay_perf_latest.json}"

"$ROOT/scripts/build_cython.sh"

cd "$ROOT"
uv run --python 3.14 python benchmarks/reproducible_perf.py \
  --events "$EVENTS" \
  --repeats "$REPEATS" \
  --warmups "$WARMUPS" \
  --output "$OUTPUT"
