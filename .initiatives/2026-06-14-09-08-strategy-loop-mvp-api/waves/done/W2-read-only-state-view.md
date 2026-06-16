# W2: Read-Only State View

**Status**: DONE
**Entry**:
W1 complete; event and action normalization surfaces exist.
**Exit**:
Strategies can inspect state through a read-only view without receiving `MarketReplayBook`.
**Parallelization**:
Sequential (1 owner) because view shape and strategy protocol touch shared API files.
**Deliverables**:
D2

## Tickets
- S2.1-state-view-contract.md
- S2.2-book-backed-state-view.md
- S2.3-state-view-tests.md

## Exit Criteria
- [x] View exposes best bid/ask, level quantity, and snapshots.
- [x] The new view does not expose mutating book methods.
- [x] Tests verify strategy-facing read behavior.

## Result

Added `MarketStateView` and `BookStateView` in `trilobite_sim.state_view`.

## Validation

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_state_view`
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_strategy_loop tests.test_strategy`
