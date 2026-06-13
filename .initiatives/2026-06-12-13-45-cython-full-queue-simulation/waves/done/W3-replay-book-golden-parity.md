# W3: Replay Book Golden Parity

**Status**: DONE
**Entry**:
Cython price-level queues pass focused queue parity tests.
**Exit**:
Cython replay book/backend passes existing golden replay fixtures in parallel
with the Python reference.
**Parallelization**:
2 tracks after queue state exists: Track A = replay book event routing; Track B =
backend contract and fixture assertions. Join on golden parity.
**Deliverables**:
D3

## Tickets
- S3.1-cython-book-state-model.md
- S3.2-market-event-routing.md
- S3.3-limit-action-promotion.md
- S3.4-golden-fixture-contract.md
- S3.5-expanded-edge-fixtures.md

## Exit Criteria
- [x] Pure market fixture passes.
- [x] Promotion maker-fill fixture passes.
- [x] Reduction-then-fill fixture passes.
- [x] Additional ask/delete/multiple-order edge fixtures are added or explicitly deferred.

## Working Notes
- 2026-06-12: Added expanded edge fixtures and verified Python and Cython
  backend parity. Validation passed:
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_golden_replay`
  and `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_backend_contract`.
