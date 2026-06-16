# Replay Engine Transition

This document defines the transition path from the Python reference replay
engine to the Cython replay backend.

## Current Roles

Python remains the reference implementation. It owns:

```text
canonical event dataclasses
JSON/CSV adapters
strategy loop
golden fixture tests
benchmark harness
reference queue semantics
```

Compiled code should initially own only the replay engine hot path:

```text
book-level market updates
trade consumption
strategy limit-order insertion
fill emission
per-level snapshots for parity
```

Adapters and strategy orchestration should not depend on compiled backend
details.

## Backend Contract

The backend contract lives in `src/trilobite_sim/engine.py`.

Required methods:

```python
apply_market_event(event) -> list[FillEvent]
apply_order_action(action) -> list[FillEvent]
snapshot(side, price) -> tuple[tuple[str, int, int | None], ...]
```

The current reference backend is:

```python
PythonReplayEngine
```

It wraps `MarketReplayBook` and is the behavior source of truth. The Cython
backend must keep passing parity against it.

## Parity Rule

The Cython backend is not acceptable merely because it is faster. It must pass
the same golden replay fixtures and lifecycle behavior as the Python backend.

The fixture harness is:

```bash
PYTHONPATH=src:cython python3 -m pytest \
  tests/test_engine_backend_contract.py \
  tests/test_cython_backend_contract.py \
  tests/test_lifecycle_replay_fixtures.py
```

The Python contract tests always run `PythonReplayEngine`. Cython parity lives
in the Cython-specific contract tests and runs when `trilobite_sim_cython` is
importable.

```python
trilobite_sim_cython.queue_backend.CythonReplayEngine
trilobite_sim_cython.queue_backend.CythonTypedReplayEngine
```

## Golden Fixtures

Fixtures live under:

```text
tests/fixtures/golden_replay/
```

They encode:

```text
config
steps
expected_fills
expected_snapshots
```

The current scenarios cover:

```text
pure market trade
promotion plus maker fill
optimistic reduction plus maker fill
```

Future backend work should add fixtures before adding behavior.

## Pure-Market Fast Path

The Python reference now uses an internal pure-market level state before
promotion. That is the state shape compiled code should start from:

```text
pure level:
  market_qty: int

mixed level:
  PriceLevelQueue-compatible chunks
```

Most public L2 replay events should stay on the pure path. A level promotes to
mixed state when our strategy order joins that price.

## Production Readiness Bar

Cython code can become the production replay path only when:

```text
golden fixtures pass for Python and Cython backends
benchmark gain is material after Python/Cython boundary cost
unsupported actions are explicit
snapshot and fill outputs are normalized
Python reference remains available for debugging
```

Until then, compiled code is an optional backend, not the source of
truth.
