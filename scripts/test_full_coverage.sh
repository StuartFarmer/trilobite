#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT/.uv-cache}"
export PYTHONPATH="$ROOT/src:$ROOT/cython"

"$ROOT/scripts/build_cython.sh"

cd "$ROOT"
uv run --python 3.14 --with pytest --with pytest-cov pytest \
  --cov=trilobite_sim \
  --cov-branch \
  --cov-fail-under=100 \
  --cov-report=term-missing \
  --cov-report="json:${COVERAGE_JSON:-/tmp/trilobite_coverage.json}"
