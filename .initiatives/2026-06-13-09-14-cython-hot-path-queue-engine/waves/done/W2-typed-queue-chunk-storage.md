# W2: Typed Queue Chunk Storage

**Status**: done
**Parallelization**: Sequential

## Goal

Replace Python list chunk operations in the optimized queue path with typed
storage while preserving snapshots and compatibility APIs.

## Tickets
- S2.1-typed-chunk-container.md
- S2.2-front-consume-with-head-index.md
- S2.3-reduction-without-list-deletes.md

## Exit Criteria
- Queue parity tests still pass.
- Optimized batch path avoids front `del list[0]` in the hot consume loop.
- Benchmark shows whether typed storage improved fill-heavy replay.

## Validation
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_queue tests.test_cython_backend_contract`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 100000`

## Benchmark Note
- `cython_queue_batch_hot`: 149,997 counted events in 0.0277s, about 5.42M
  events/sec.
