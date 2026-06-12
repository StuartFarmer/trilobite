# Rust Replay Engine

This document captures the current Rust backend workflow.

## Current Crate

```text
crates/trilobite_sim_compiled/
```

The crate is a PyO3-compatible Rust backend spike. Python remains the reference
engine until the compiled backend passes the golden fixture contract tests.

## Rust Unit Tests

Run:

```bash
cd crates/trilobite_sim_compiled
cargo test --offline
```

## Python Extension Build

The local build tool path is `uvx maturin`.

Build the wheel from the repo root:

```bash
UV_CACHE_DIR=.uv-cache uvx maturin build \
  --manifest-path crates/trilobite_sim_compiled/Cargo.toml \
  --features extension-module \
  --interpreter python3 \
  --out .wheels
```

Install into a local ignored target:

```bash
python3 -m pip install \
  --target .python-extensions \
  --force-reinstall \
  .wheels/trilobite_sim_compiled-0.1.0-cp314-cp314-macosx_11_0_arm64.whl
```

Import smoke:

```bash
PYTHONPATH=.python-extensions python3 -c \
  'import trilobite_sim_compiled; print(trilobite_sim_compiled)'
```

## Current Limitation

The module imports and now passes the current golden replay fixtures through the
backend contract when installed into `.python-extensions`.

Run Python parity with:

```bash
PYTHONPATH=src:.python-extensions PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest tests.test_engine_backend_contract
```

Run the full suite with:

```bash
PYTHONPATH=src:.python-extensions PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest discover -s tests
```

## Benchmark Result

With per-event PyO3 calls, the compiled backend is slower than the optimized
Python in-process path:

```text
Python pure_market_updates      ~5.29M/s
Python full_replay_noop         ~3.78M/s
compiled_pure_updates           ~0.32M/s
compiled_full_noop              ~0.32M/s
```

This does not mean Rust is the wrong direction. It means the production Rust
path should not call Python once per event. The useful architecture is:

```text
Python: configure job, load strategy/package metadata, submit run
Rust: replay loop, book state, strategy state, fills, metrics
Python: receive summarized results/artifacts
```

## Next Rust Direction

The next Rust development lane is Rust-native strategies with minimal Python
interfacing. The Python layer should eventually submit a job to a runner, while
the Rust process owns the event loop and strategy callbacks.

For Pythonic strategy authors, keep a separate exploration lane for Numba and
Cython strategy kernels. See `docs/compiled_strategy_options.md`.
