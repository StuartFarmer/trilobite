# W1: Typed Book Store Skeleton

## Status

Complete

## Objective

Introduce typed Cython book storage while leaving the existing backend untouched.

## Tickets

- `T1_TYPED_LEVEL_RECORD.md`
- `T2_TYPED_SIDE_BOOK.md`
- `T3_TYPED_BOOK_SNAPSHOT_ADAPTER.md`

## Result

Added `CythonTypedSideBook`, a C++ ordered-map backed sparse price-level store for one side of the book. Bids use negative keys so best-price lookup is ordered naturally for both bid and ask sides.

The existing dict-backed `CythonReplayEngine` remains unchanged. Replay wiring is intentionally deferred to W2.

## Validation

- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_typed_side_book`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
