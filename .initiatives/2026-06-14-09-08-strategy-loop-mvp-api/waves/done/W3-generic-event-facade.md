# W3: Generic Event Facade

**Status**: DONE
**Entry**:
W1 and W2 complete.
**Exit**:
Generic `Event` objects can update the Python reference backend for known market-data types.
**Parallelization**:
2 parallel tracks: Track A = S3.1 adapters, Track B = S3.2 engine facade, then S3.3 joins with parity tests.
**Deliverables**:
D3

## Tickets
- S3.1-known-event-adapters.md
- S3.2-engine-apply-event-facade.md
- S3.3-generic-event-parity-tests.md

## Exit Criteria
- [x] `book_level` dict events match current `BookLevelEvent` behavior.
- [x] `trade` dict events match current `TradeEvent` behavior.
- [x] Unknown event policy is deterministic and tested.
- [x] Existing `apply_market_event()` remains available.

## Result

Added `trilobite_sim.event_adapters.market_event_from_generic()` and `PythonReplayEngine.apply_event()`.

## Validation

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_strategy_loop`
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_engine_backend_contract`
