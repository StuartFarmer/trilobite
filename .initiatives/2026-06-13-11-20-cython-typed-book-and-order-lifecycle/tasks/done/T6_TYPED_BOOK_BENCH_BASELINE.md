# T6: Typed Book Benchmark Baseline

## Status

Complete

## Goal

Measure the first typed book implementation against the dict-backed Cython backend.

## Scope

- Add benchmark cases for book-event replay and best-price traversal.
- Report throughput and relative speedup/regression.

## Acceptance

- Benchmark output includes Python reference, dict-backed Cython, and typed Cython where available.

## Result

Added `cython_typed_book_hot` to `benchmarks/replay_perf.py`. A 10k-row smoke run reported about 88M typed book rows/sec.
