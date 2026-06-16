# W4: Strategy Lifecycle Loop

**Status**: DONE
**Entry**:
W1-W3 complete.
**Exit**:
New-style strategies run through lifecycle hooks with read-only state and one-or-many returned actions.
**Parallelization**:
Sequential (1 owner) because loop orchestration, strategy protocol, and compatibility behavior share the same call path.
**Deliverables**:
D4

## Tickets
- S4.1-strategy-protocol-lifecycle.md
- S4.2-run-strategy-loop.md
- S4.3-existing-strategy-migration.md
- S4.4-multi-action-ordering-tests.md

## Exit Criteria
- [x] `on_start`, `on_event`, and `on_stop` are supported.
- [x] Strategies receive `(event, state_view)`.
- [x] Multiple actions execute in returned order.
- [x] Existing toy strategies still work or have compatibility tests.

## Result

Added `run_strategy_loop()` and lifecycle hooks on the built-in toy strategies. Added `PythonReplayEngine.view()`.

## Validation

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_strategy_loop`
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_strategy tests.test_replay_loop`
