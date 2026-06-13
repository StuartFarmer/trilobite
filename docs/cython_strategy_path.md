# Cython Strategy Path

This lane keeps the Python replay contract and compiles strategy code that still
looks close to Python.

## Current Prototype

The optional package lives in:

```text
cython/trilobite_sim_cython/
```

It currently contains:

```text
CythonOneShotLimitStrategy
should_quote_spread
count_quoteable_spreads
run_quoteable_spread_loop
```

`CythonOneShotLimitStrategy` implements the same contract as the Python
strategy objects:

```text
on_event(event, book) -> OrderAction | None
```

This means it can be passed directly into `run_replay(...)`.

`count_quoteable_spreads` is the more representative performance direction. It
accepts typed buffer inputs and runs the loop inside Cython instead of crossing
the Python/Cython boundary once per event.

`run_quoteable_spread_loop` is the first typed replay-loop boundary. It consumes
columnar `array("q")` fields for market events and emits compact primitive action
columns.

## Typed Event Batch

The Python-side typed batch lives in:

```text
src/trilobite_sim/cython_events.py
```

The current fields are:

```text
ts_ns: event timestamp
kind: event kind, currently book or trade
side: bid/ask encoding; trade rows keep taker side
price: integer tick price
qty: integer quantity
```

The adapter is:

```text
market_events_to_cython_batch(events)
```

This converts the existing `BookLevelEvent` and `TradeEvent` dataclasses into
typed buffers without adding NumPy as a dependency.

## Build

From the `cython/` directory:

```bash
UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools \
  python setup.py build_ext --inplace
```

Then run tests with both source roots on `PYTHONPATH`:

```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest tests.test_cython_strategy

PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest tests.test_cython_typed_replay
```

Without the compiled extension, the Cython-specific tests skip.

## Why Start Here

This is not the final high-throughput architecture. It proves the strategy
authoring model first:

```text
Python replay loop
Python book
Cython strategy object
Python action/fill dataclasses
```

That boundary still pays Python object costs. The next useful benchmark is a
compiled Cython replay loop that calls a Cython strategy directly over typed
event rows. That is where Cython can compete with the Rust runner lane while
remaining more familiar to Python strategy authors.

The benchmark file includes an optional Cython bulk-kernel case:

```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 \
  python3 benchmarks/replay_perf.py --events 1000000
```

It also includes the typed replay-loop boundary cases:

```text
event_batch_build
python_typed_reference
cython_typed_loop
```

On a 100,000-event smoke run, the local results were:

```text
event_batch_build        ~3.35M events/s
python_typed_reference   ~4.24M effective rows/s
cython_typed_loop        ~8.80M effective rows/s
```

These are not full-backtest numbers. They measure the typed signal/action loop
boundary before queue mechanics, fills, fees, or metrics are included.

## Strategy Authoring Shape

The Cython hot path should look like:

```text
typed input buffers
typed strategy state
compiled loop
compact primitive outputs
Python materialization after the loop
```

Strategy authors should keep dynamic Python objects, arbitrary callbacks, file
I/O, plotting, and result analysis outside the compiled loop. The compiled loop
is for state updates and signal/action decisions over primitive fields.

## Current Decision Point

There are three reasonable next directions:

```text
1. Keep Cython as a signal-kernel lane and leave queue simulation to Python/Rust.
2. Port a narrow top-of-book simulator to Cython for faster strategy iteration.
3. Port queue mechanics to Cython only if typed-loop benchmarks justify the added correctness burden.
```

The current recommendation is option 1 or 2. Full queue mechanics should not move
to Cython until the typed event transport and compact action output are stable
under more realistic strategy workloads.

## Next Step

Extend the typed event-row loop toward a minimal top-of-book strategy runner:

```text
typed event rows
typed strategy state
compact action rows
Python callback only after loop completion
```
