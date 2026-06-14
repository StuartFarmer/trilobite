# T16: Golden Lifecycle Fixtures

## Status

Complete

## Goal

Create small, deterministic lifecycle fixtures.

## Scope

- Limit placement.
- Market taking.
- Cancel before fill.
- Reduce before fill.
- Replace price and size.
- Partial and full fill transitions.

## Acceptance

- Fixtures run through Python and Cython parity tests.

## Result

Added `tests/fixtures/lifecycle_replay/cancel_reduce_replace.json` and `tests/test_lifecycle_replay_fixtures.py`, running the same fixture through Python and Cython backends.
