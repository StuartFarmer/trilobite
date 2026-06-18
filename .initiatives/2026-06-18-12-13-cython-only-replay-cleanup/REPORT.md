# Analysis Report: Cython-Only Replay Cleanup

## Executive Summary
- Highest impact: product replay code still imports and exposes Python replay
  implementation paths, so the codebase is not Cython-only deletion-ready.
- High impact: `CythonReplayEngine` remains a public compiled backend even
  though `CythonTypedReplayEngine` is the intended canonical engine.
- High impact: `run_replay` is still book-first and bypasses the backend
  contract used by the strategy loop.
- Medium impact: tests, benchmarks, notebooks, examples, and docs still encode
  Python fallback and Python-oracle assumptions.
- Medium impact: `QueueConfig` is colocated with the Python book implementation,
  forcing Cython product code to import `trilobite_sim.book`.

## Findings

### 1. Product backend resolution still depends on Python replay fallback
- Evidence: `src/trilobite_sim/engine.py` imports `MarketReplayBook` and
  `QueueConfig` from `trilobite_sim.book`, defines `PythonReplayEngine`, returns
  it for `backend == "python"`, and falls back to it when `backend == "auto"`
  cannot import Cython.
- Impact: deleting the Python implementation would break product replay
  imports and backend resolution. It also contradicts the product direction that
  Cython is canonical.
- Recommendation: make `CythonTypedReplayEngine` the resolver target for product
  replay, remove explicit Python backend mode from product APIs, and make
  missing Cython an actionable setup/build failure.
- Risk: tools or notebooks that currently rely on Python fallback will need
  migration to explicit typed Cython validation or separate historical examples.

### 2. The legacy `CythonReplayEngine` remains a public backend
- Evidence: `cython/trilobite_sim_cython/queue_backend.pyx` defines both
  `CythonTypedReplayEngine` and `CythonReplayEngine`; `cython/trilobite_sim_cython/__init__.py`
  exports both; tests instantiate both in Cython contract coverage.
- Impact: two Cython replay surfaces preserve ambiguity about the canonical
  backend and force tests/docs to carry compatibility expectations.
- Recommendation: remove `CythonReplayEngine` source and exports, migrate tests
  to `CythonTypedReplayEngine`, and retain only lower-level typed helpers that
  are still part of the product path.
- Risk: generated C/C++ artifacts and old tests may hide references that only
  fail after a clean extension rebuild.

### 3. `run_replay` bypasses the backend contract with `MarketReplayBook`
- Evidence: `src/trilobite_sim/replay.py` defines `run_replay(events, *,
  book: MarketReplayBook, strategy: Strategy)` and private `_apply_market_event`
  / `_apply_order_action` helpers that duplicate engine dispatch logic.
- Impact: code can still run through the Python book without touching the
  Cython backend, which defeats a single canonical product path.
- Recommendation: migrate `run_replay` callers to `run_strategy_loop` or replace
  `run_replay` with a backend-based compatibility shim that resolves typed
  Cython and does not accept `book=`.
- Risk: older examples, Cython strategy tests, and docs use `run_replay`; they
  will need coordinated updates.

### 4. Strategy state view still carries Python book-specific surface
- Evidence: `src/trilobite_sim/state_view.py` imports `MarketReplayBook` and
  defines `BookStateView` next to `EngineStateView`. `EngineStateView` currently
  returns placeholder `None` or `()` for order/accounting methods even though
  typed Cython has order registry state.
- Impact: strategy-visible state is not fully owned by the canonical backend,
  and future strategy APIs may silently see incomplete order state.
- Recommendation: remove `BookStateView`, make `EngineStateView` the only
  strategy-facing state wrapper, and wire order/open-order reads to typed Cython
  where supported.
- Risk: strategies that assume placeholder state behavior may observe richer
  values and need test updates.

### 5. Tests still use Python implementation as the replay oracle
- Evidence: `tests/test_strategy_loop.py`, `tests/test_replay_loop.py`,
  `tests/test_golden_replay.py`, `tests/test_cython_backend_contract.py`,
  `tests/test_cython_replay_loop.py`, `tests/test_book.py`, and
  `tests/test_queue.py` import or instantiate `PythonReplayEngine`,
  `MarketReplayBook`, `PriceLevelQueue`, or `QueueConfig` from `book.py`.
- Impact: removing Python replay code would fail the test suite even if typed
  Cython behavior is correct. Python-oracle comparisons also make the wrong
  implementation appear authoritative.
- Recommendation: preserve behavior coverage through golden fixtures, typed
  Cython snapshots/fills, lean output rows, and direct typed queue tests rather
  than Python matcher comparisons.
- Risk: fixture coverage must be broad enough to replace the lost Python oracle.

### 6. Benchmarks, notebooks, examples, and docs still advertise Python paths
- Evidence: `README.md` documents `backend="python"` and `run_replay(...,
  book=MarketReplayBook(...))`; notebooks `04` and `06` use explicit
  `backend='python'`; `benchmarks/replay_perf.py` imports and benchmarks
  `MarketReplayBook` and `PythonReplayEngine`; `examples/replay_poc.py` uses
  `MarketReplayBook`.
- Impact: public-facing material conflicts with the intended Cython-only
  architecture and will keep users on deprecated surfaces.
- Recommendation: update examples/notebooks/docs/benchmarks to present typed
  Cython as canonical, with any Python reference material clearly retired or
  removed.
- Risk: removing comparison benchmarks may reduce historical perf context unless
  replaced with reproducible typed Cython benchmark cases.

## Quick Wins
- Remove `backend="python"` examples and docs language from product README.
- Change notebook `04` and `06` to compare typed Cython modes or remove Python
  sections.
- Stop exporting `CythonReplayEngine` from `trilobite_sim_cython.__init__`.
- Move `QueueConfig` to a neutral config module and update imports.

## Medium Changes
- Replace `run_replay` book-first usage with backend-first replay or migrate all
  callers to `run_strategy_loop`.
- Replace Python-oracle tests with golden fixture and typed Cython output
  assertions.
- Rework benchmarks to benchmark typed Cython product paths only, with optional
  historical Python comparison removed from the main harness.
- Expand `EngineStateView` so strategy state uses typed Cython order snapshots
  where available.

## High-Risk Decisions
- Whether to delete `run_replay` outright or keep it as a backend-based
  compatibility shim without `book=`.
- Whether to delete Python replay modules now or first quarantine them as
  non-product historical/reference code.
- Whether missing Cython should fail import-time, resolver-time, or first
  replay execution.
- Whether generated C/C++ extension files are treated as source artifacts or
  build outputs during the removal of `CythonReplayEngine`.

## Guardrails
- No Python fallback in product replay resolver after cleanup.
- No public export of `CythonReplayEngine`.
- No tests whose primary replay assertion depends on `PythonReplayEngine` or
  `MarketReplayBook`.
- Golden fixture coverage must cover positive, negative, edge, failure, and
  branch-heavy replay behavior before Python-oracle tests are removed.
- Rebuild Cython before final validation to catch stale generated extension
  state.
