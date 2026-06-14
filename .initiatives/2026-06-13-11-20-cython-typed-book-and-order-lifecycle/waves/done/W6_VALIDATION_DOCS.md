# W6: Validation, Benchmarks, Docs

## Status

Complete

## Objective

Make the new backend measurable, documented, and safe to integrate.

## Tickets

- `T16_GOLDEN_LIFECYCLE_FIXTURES.md`
- `T17_TYPED_BACKEND_BENCHMARKS.md`
- `T18_LIFECYCLE_DOCS.md`

## Result

Added lifecycle golden fixture coverage, lifecycle benchmark rows, and backend semantics documentation.

Benchmark smoke at 10k synthetic events:

- `python_lifecycle_replay`: about 0.59M events/sec
- `cython_lifecycle_hot`: about 3.25M events/sec
- `cython_typed_book_hot`: about 78.7M book rows/sec

## Validation

- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_lifecycle_replay_fixtures`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 10000`
