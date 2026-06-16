# Compiled Strategy Options

There are two viable Python-friendly compiled-strategy lanes.

## Cython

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
benchmark evidence supports batching typed data across the Python/Cython
boundary rather than calling into compiled code once per market event.

## Numba

Numba is attractive for Python-authored numeric strategy logic. Current Numba
version support information lists recent releases supporting Python versions
from 3.10 up to, but not including, 3.15. That makes it plausible for this
repo's current Python 3.14 environment.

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

## Sources

- Numba installation/version support: https://numba.readthedocs.io/en/stable/user/installing.html
- Cython installation requirements: https://cython.readthedocs.io/en/latest/src/quickstart/install.html
