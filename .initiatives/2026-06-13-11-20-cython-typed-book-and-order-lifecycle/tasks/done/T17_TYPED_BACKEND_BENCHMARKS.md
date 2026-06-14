# T17: Typed Backend Benchmarks

## Status

Complete

## Goal

Measure the typed backend against existing paths.

## Scope

- Extend existing replay benchmarks.
- Include book event replay, strategy action replay, and lifecycle-heavy replay.

## Acceptance

- Benchmark command reports comparable rows for all available backends.

## Result

Added `python_lifecycle_replay`, `cython_lifecycle_hot`, and `cython_typed_book_hot` benchmark rows to `benchmarks/replay_perf.py`.
