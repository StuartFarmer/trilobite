# W1: Primitive Fill Hot Path

**Status**: done
**Parallelization**: Sequential

## Goal

Remove `FillEvent` dataclass materialization from Cython batch replay while
keeping the object backend unchanged.

## Tickets
- S1.1-primitive-fill-collector.md
- S1.2-python-reference-batch-equality.md
- S1.3-benchmark-optimized-batch-path.md

## Exit Criteria
- Optimized batch output matches Python reference fills on focused fixtures.
- Existing Cython object backend tests still pass.
- Benchmark suite includes an optimized batch line.

## Validation
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_backend_contract tests.test_cython_queue`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 100000`
