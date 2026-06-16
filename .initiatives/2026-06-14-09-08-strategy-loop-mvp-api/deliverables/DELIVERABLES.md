# Deliverables

## D1: Generic Event And Action Normalization
**Outcome**:
Introduce an MVP `Event` dataclass and action normalization helper for `None`, one action, or ordered action sequences.
**Demo**:
`PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_events tests.test_strategy_loop`
**Acceptance Checks**:
- [x] `Event` supports `ts_ns`, `type`, `payload`, `symbol`, `source`, `seq`, and `meta`.
- [x] `normalize_actions()` preserves returned action order.
- [x] Existing canonical order action dataclasses remain supported.
**Dependencies**:
None.
**Notes**:
Keep dict payloads intentionally simple; do not introduce generic payload typing in this MVP.

## D2: Read-Only State View
**Outcome**:
Expose a strategy-facing state view that wraps the current book/engine without allowing direct mutation.
**Demo**:
`PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_state_view`
**Acceptance Checks**:
- [x] Strategies can query best bid/ask and level snapshots through the view.
- [x] The view does not expose mutable `MarketReplayBook` internals.
- [x] Current book semantics remain unchanged.
**Dependencies**:
D1.
**Notes**:
Initial state view may return empty/default values for account/PnL surfaces until those systems exist.

## D3: Generic Event Application Facade
**Outcome**:
Add a Python-level `apply_event()` facade that accepts generic `Event` objects and delegates known market event types into the existing reference backend.
**Demo**:
`PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_engine_backend_contract tests.test_strategy_loop`
**Acceptance Checks**:
- [x] `book_level` and `trade` generic events adapt to current `BookLevelEvent` and `TradeEvent` behavior.
- [x] Unknown event types are ignored or surfaced deterministically according to the chosen MVP policy.
- [x] Existing `apply_market_event()` remains available.
**Dependencies**:
D1, D2.
**Notes**:
Do not route Cython hot paths through generic dict events.

## D4: Strategy Lifecycle Loop
**Outcome**:
Add a new strategy loop that calls `on_start(state)`, `on_event(event, state)`, normalizes actions, applies them centrally, and calls `on_stop(state)`.
**Demo**:
`PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_replay_loop tests.test_strategy`
**Acceptance Checks**:
- [x] Strategies receive only the generic event and read-only state view.
- [x] Strategy-owned context remains inside strategy instances.
- [x] Multiple returned actions execute in returned order.
- [x] Existing `run_replay()` behavior remains compatible or is covered by an adapter.
**Dependencies**:
D1, D2, D3.
**Notes**:
This deliverable should be additive until callers migrate.

## D5: Compatibility, Tests, And Docs
**Outcome**:
Preserve existing market replay tests while documenting the new API and migration path.
**Demo**:
`PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
**Acceptance Checks**:
- [x] Existing Python replay tests still pass.
- [x] Cython-enabled tests still pass when extensions are built.
- [x] `docs/strategy_loop_mvp.md` reflects implemented behavior.
- [x] At least one example strategy demonstrates the new loop.
**Dependencies**:
D1-D4.
**Notes**:
If Cython extensions are built, validate with `PYTHONPATH=src:cython`.
