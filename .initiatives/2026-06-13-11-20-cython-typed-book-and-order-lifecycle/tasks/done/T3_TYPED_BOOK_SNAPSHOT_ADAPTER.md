# T3: Typed Book Snapshot Adapter

## Status

Complete

## Goal

Expose typed book state to Python for tests and notebooks.

## Scope

- Return simple Python snapshots only at inspection boundaries.
- Avoid adding Python conversions inside hot replay loops.

## Acceptance

- Tests can assert level state without reaching into internal Cython structures.

## Result

Added `snapshot_levels()` and `best_price()` Python-facing inspection methods. Conversions happen only at explicit inspection boundaries.
