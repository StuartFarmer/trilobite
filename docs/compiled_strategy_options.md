# Compiled Strategy Options

There are two viable compiled-strategy lanes.

## Lane A: Rust-Native Runner

This is the high-throughput path.

```text
Rust engine
Rust strategy trait
Rust replay loop
minimal Python job submission
artifact/result return to Python
```

Why this matters:

```text
Per-event Python/Rust calls are currently slower than optimized Python.
Moving only the book to Rust is not enough if Python still calls every event.
The event loop and strategy callback need to live together in Rust.
```

Best use:

```text
production backtests
large event streams
parameter sweeps
runner jobs
strategy code that can be written against a strict Rust trait
```

Main cost:

```text
strategy authors must write Rust or generate Rust from a constrained DSL
```

## Lane B: Python-Friendly Compilers

This is the adoption path for Pythonic strategy authors.

### Numba

Numba is attractive for Python-authored numeric strategy logic. Current Numba
version support information lists recent releases supporting Python versions
from 3.10 up to, but not including, 3.15. That makes it plausible for this repo's
current Python 3.14 environment.

Good fit:

```text
numeric indicators
array-oriented signal generation
typed state machines
parameter sweeps
batch precomputation
```

Poor fit:

```text
rich Python objects
dynamic strategy plugins
per-event callbacks with arbitrary Python containers
direct integration with the current object-heavy book model
```

Recommendation:

```text
Explore Numba for strategy signal kernels and batch computations, not as the
central order book implementation.
```

### Cython

Cython is attractive when we want Python-like source with explicit typed hot
paths. It requires a C compiler and Python headers, so the toolchain is more
involved than pure Python/Numba, but easier for many Python users than Rust.

Good fit:

```text
typed strategy state classes
hot per-event loops that still feel Python-adjacent
bridging Python APIs to C-speed internals
```

Poor fit:

```text
zero-build user strategy scripts
users without compiler toolchains
rapid notebook-style iteration
```

Recommendation:

```text
Explore Cython as a middle path for Pythonic strategies that need compiled
per-event loops, especially if we can provide templates.
```

Current prototype:

```text
docs/cython_strategy_path.md
docs/cython_queue_backend.md
cython/trilobite_sim_cython/
```

The first working shape compiles a strategy object compatible with
`run_replay(...)`, a bulk typed spread-scan kernel, and a typed
quoteable-spread replay loop. The queue backend now also exists as a parallel
drop-in implementation that passes current golden fixture parity. Early
benchmark evidence supports the same boundary lesson as Rust: call into compiled
code with a batch of typed data, not once per market event.

## Suggested Direction

Run both lanes:

```text
1. Rust-native runner for maximum throughput and production jobs.
2. Numba/Cython strategy experiments for Pythonic authoring and adoption.
```

The critical benchmark should not just measure compiled function speed. It must
measure full backtest shape:

```text
load events
maintain book state
call strategy
process actions/fills
produce metrics
```

## Sources

- Numba installation/version support: https://numba.readthedocs.io/en/stable/user/installing.html
- Cython installation requirements: https://cython.readthedocs.io/en/latest/src/quickstart/install.html
- maturin build/develop behavior: https://www.maturin.rs/
