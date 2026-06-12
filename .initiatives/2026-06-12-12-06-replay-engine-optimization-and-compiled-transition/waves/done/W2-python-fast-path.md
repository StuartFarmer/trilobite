# W2: Python Fast Path

**Status**: DONE
**Entry**:
Golden fixtures and benchmark workloads are available.
**Exit**:
Pure-market level state avoids queue machinery until promotion, with tests and benchmark comparison.
**Parallelization**:
Sequential (1 owner): state model first, then integration, then benchmark comparison.
**Deliverables**:
D2

## Tickets
- S2.1-level-state-design.md
- S2.2-pure-market-implementation.md
- S2.3-promotion-and-snapshot-semantics.md
- S2.4-fast-path-benchmark-report.md

## Exit Criteria
- [x] Existing tests and golden fixtures pass unchanged.
- [x] Pure-market levels use lightweight state.
- [x] Strategy-order insertion promotes to mixed queue state correctly.
- [x] Benchmark results are compared against W1 baseline.

## Working Notes
- 2026-06-12: Started W2 execution.
- 2026-06-12: Added internal `BookLevelState` pure-market representation and
  lazy promotion to `PriceLevelQueue`.
- 2026-06-12: Full tests passed:
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
  -> 43 tests passing.
- 2026-06-12: Fast-path benchmark improved pure_market_updates from
  1,575,164/s to 5,119,692/s and full_replay_noop from 1,466,483/s to
  3,565,056/s. Remaining pure replay cost is dispatch/dict lookup/strategy hook,
  not queue mutation.
