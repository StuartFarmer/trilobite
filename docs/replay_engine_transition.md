# Replay Engine Transition

This document defines the transition path from the Python reference replay
engine to a compiled backend.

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

Adapters and strategy orchestration should not depend on Rust/PyO3 details.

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

It wraps `MarketReplayBook` and is the behavior source of truth until a compiled
backend passes parity.

## Parity Rule

A compiled backend is not acceptable merely because it is faster. It must pass
the same golden replay fixtures as the Python backend.

The fixture harness is:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_engine_backend_contract
```

The test always runs `PythonReplayEngine`. It also attempts to import:

```python
trilobite_sim_compiled.CompiledReplayEngine
```

If that module is unavailable, the compiled backend test is skipped. Once the
compiled module exists, the same fixtures must pass through both backends.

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

Future compiled work should add fixtures before adding behavior.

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

Compiled code can become the production replay path only when:

```text
golden fixtures pass for Python and compiled backends
benchmark gain is material after Python/Rust boundary cost
unsupported actions are explicit
snapshot and fill outputs are normalized
Python reference remains available for debugging
```

Until then, compiled code is a spike or optional backend, not the source of
truth.

## Spike Result: 2026-06-12

The first compiled spike created:

```text
crates/trilobite_sim_compiled/
```

Validated command:

```bash
cd crates/trilobite_sim_compiled
cargo test --offline
```

Current result:

```text
pure_market_trade_matches_golden_scenario ... ok
```

What is proven:

```text
Rust toolchain is available locally
PyO3 0.27.2 is available in the local Cargo registry
minimal compiled pure-market set/trade/snapshot logic builds offline
one golden-equivalent pure-market scenario passes in Rust
```

What remains blocked or incomplete:

```text
maturin is not installed, so Python import parity is not wired yet
compiled backend does not yet implement promotion to mixed queue state
compiled backend does not yet implement strategy order insertion or fills
compiled backend test is Rust-only; Python contract test still skips compiled backend
```

Decision:

```text
Continue with Rust + PyO3, but keep Python as the source of truth.
The next compiled step should add a real Python extension build path, then make
trilobite_sim_compiled.CompiledReplayEngine pass at least the pure_market_trade
fixture through tests.test_engine_backend_contract.
```
