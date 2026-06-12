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

## Next Step

Add a typed event-row loop in Cython:

```text
memoryview/array of event rows
Cython strategy state
Python callback only for final result materialization
```
