# W2: Price-Level Queue Parity

**Status**: DONE
**Entry**:
W1 backend shell and Cython build surface are available.
**Exit**:
Cython price-level queue behavior matches Python `PriceLevelQueue` tests.
**Parallelization**:
Sequential (1 owner) because queue internals are a shared mutable state model.
Tests can be authored alongside implementation, but changes hit the same module.
**Deliverables**:
D2

## Tickets
- S2.1-cython-chunk-state-model.md
- S2.2-insert-and-append-parity.md
- S2.3-reduction-policy-parity.md
- S2.4-trade-consumption-and-fill-rows.md
- S2.5-queue-snapshot-tests.md

## Exit Criteria
- [x] Cython queue snapshots match Python queue snapshots.
- [x] Reduction policies match pessimistic, optimistic, and split behavior.
- [x] Trade consumption emits correct maker fill rows.

## Working Notes
- 2026-06-12: Added focused Cython queue mechanics tests and verified the
  built extension. Validation passed:
  `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_queue`
  and default test discovery without the Cython path.
