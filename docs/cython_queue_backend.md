# Cython Queue Backend

The Cython full-queue backend is the canonical replay engine path. The Python
book remains useful for low-level queue semantics and debugging, but product
code should resolve replay engines through `create_replay_engine("cython")` or
`create_replay_engine("auto")`.

## Current Backend

The optional backend lives in:

```text
cython/trilobite_sim_cython/queue_backend.pyx
```

It exposes:

```text
CythonPriceLevelQueue
CythonOrderRegistry
CythonTypedReplayEngine
CythonTypedBook
CythonTypedSideBook
run_queue_replay_batches
run_one_shot_limit_replay_batches
run_typed_book_event_batches
```

`CythonTypedReplayEngine` implements the replay backend contract:

```text
apply_market_event(event) -> list[FillEvent]
apply_order_action(action) -> list[FillEvent]
snapshot(side, price) -> tuple rows
view() -> EngineStateView
snapshot_order(order_id) -> tuple row | None
snapshot_orders() -> tuple rows
```

This lets strategies use the same read-only state API against the canonical
compiled backend.

## Build

From the `cython/` directory:

```bash
UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools \
  python setup.py build_ext --inplace
```

Generated `.c`, `.cpp`, `.so`, and build artifacts are ignored.

## Validation

Default no-Cython suite:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests
```

Built Cython backend checks:

```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest tests.test_cython_queue tests.test_cython_backend_contract
```

Golden replay parity:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest tests.test_golden_replay

PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest tests.test_cython_backend_contract
```

## Supported Behavior

The Cython backend currently supports:

```text
book set/delete
public trades
limit-order insertion
market-order taking
cancel/reduce/replace lifecycle actions
queue promotion
placement_ahead_fraction
optimistic_cancel_probability
maker fills
snapshots
```

For typed batch rows, explicit book deletes are encoded separately from book
sets so the optimized path can replay fixture delete behavior without falling
back to object events.

Supported golden fixtures currently include:

```text
ask_side_maker_fill
delete_pure_level
exhausted_reduction_keeps_us
multiple_our_orders_fill_in_order
pure_market_trade
promotion_maker_fill
reduction_then_fill
```

## Batch Runner

`run_queue_replay_batches` accepts typed market rows and typed order-action rows,
merges them by timestamp, and returns primitive fill columns:

```text
fill_ts_ns
fill_order_id
fill_side
fill_price
fill_qty
fill_maker
```

This is the path intended for throughput experiments. It now bypasses
`FillEvent` allocation in the hot trade-consumption loop and writes primitive
fill columns directly.

Lifecycle semantics for market orders, cancels, reduces, and replaces are
recorded in `docs/cython_lifecycle_backend.md`.

## Implementation Shape

There are three lanes:

```text
Cython object replay:
  CythonTypedReplayEngine object methods -> list[FillEvent]

Cython batch replay:
  run_queue_replay_batches -> typed queue chunks -> primitive fill arrays

Cython explicit typed batch replay:
  CythonTypedReplayEngine -> typed price store + order registry
  run_typed_queue_replay_batches -> primitive fill arrays

Cython typed book store:
  CythonTypedBook -> CythonTypedSideBook -> C++ ordered map

Cython end-to-end typed loop:
  typed market rows -> compiled strategy policy -> typed actions/fills
```

`CythonPriceLevelQueue` stores queue chunks in typed C++ vectors and uses a head
cursor for front consumption. Snapshots and object-step methods remain available
for tests and gradual integration.

## End-To-End Typed Loop

`run_one_shot_limit_replay_batches` is the first full typed replay-loop surface.
It consumes market event columns, applies each market event to the Cython book,
emits one compiled limit action at the triggering event timestamp, applies that
action, and returns primitive action/fill columns.

This mirrors the Python `run_replay` order for the supported policy:

```text
apply market event
strategy emits action, if any
apply action
```

The current compiled policy is intentionally narrow: one-shot limit order only.
Arbitrary Python callback strategies should use `run_strategy_loop()` with the
canonical Cython backend resolver.

## Benchmark Snapshot

Smoke command:

```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 \
  python3 benchmarks/replay_perf.py --events 100000
```

Representative local queue cases:

```text
cython_resolved_queue_object ~1.14M/s
cython_queue_object      ~1.64M/s
cython_replay_oneshot    ~1.11M/s
cython_queue_batch_hot   ~5.45M/s
cython_replay_oneshot_hot ~5.47M/s
```

These are synthetic smoke numbers. They are useful for boundary comparison, not
production readiness.

## Integration Posture

Use the typed Cython backend as the canonical backend:

```text
Python reference remains authoritative.
Cython runs in parallel behind optional tests.
Golden fixture parity is required before trusting behavior.
Benchmark evidence informs integration, but does not replace parity.
```

The gradual integration path is:

```text
1. Keep Python default.
2. Run Cython backend in test/benchmark jobs.
3. Add higher-level runner option for backend selection.
4. Compare outputs on the same event/action streams.
5. Promote only specific workloads after parity and performance are proven.
```

## Remaining Gaps

Before production use, the Cython backend still needs:

```text
larger fixture coverage
streaming packed event file integration
memory profiling under many price levels
batch snapshot/materialization policy
runner-level backend selection
typed book store integration into queue-bearing replay engine
deeper typed storage for queue-bearing level objects
```

The next useful initiative is broader fixture coverage plus a runner-level
backend selector that can execute Python and Cython on the same replay stream
and compare fills/actions/snapshots.
