# Deliverables

## D1: Backend Resolver API
**Outcome**:
`run_strategy_loop` accepts a backend selection concept and defaults to
Cython-first `auto` resolution while preserving explicit Python and injected
engine usage.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run --python 3.14 --with pytest pytest tests/test_strategy_loop.py tests/test_engine_backend_contract.py -q`
**Acceptance Checks**:
- [x] `backend="auto"` prefers `CythonTypedReplayEngine` when importable.
- [x] `backend="auto"` falls back to `PythonReplayEngine` when Cython is absent.
- [x] `backend="cython"` fails loudly when Cython is absent.
- [x] `backend="python"` and injected engine instances remain supported.
**Dependencies**:
None.
**Notes**:
The resolver should live at the engine/backend boundary, not inside notebooks.

## D2: Cython Product Backend Tests
**Outcome**:
Tests encode the product policy: typed Cython is preferred, Python is reference
fallback, and object Cython remains parity/compatibility coverage rather than
the default.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run --python 3.14 --with pytest pytest tests/test_cython_backend_contract.py tests/test_lifecycle_replay_fixtures.py -q`
**Acceptance Checks**:
- [x] Resolver tests do not depend on whether local Cython is built.
- [x] Existing Cython parity coverage still runs when extension modules are
  available.
- [x] Strategy-loop output tests cover the canonical backend resolver path.
**Dependencies**:
D1.
**Notes**:
Use import monkeypatching for missing-extension behavior instead of requiring
separate environments.

## D3: Product Notebook Migration
**Outcome**:
Product-facing notebooks use the canonical backend API instead of direct
Python/Cython manual paths.
**Demo**:
Execute updated notebook code paths with the repository's existing notebook test
or a direct notebook execution command if no runner exists.
**Acceptance Checks**:
- [x] `notebooks/08_lean_simulation_outputs.ipynb` uses canonical backend
  selection.
- [x] `notebooks/07_strategy_loop_market_maker.ipynb` presents the canonical
  product path if it runs strategy loops.
- [x] `notebooks/04_replay_loop_and_backend_paths.ipynb` is either reframed as
  a backend architecture/parity appendix or simplified around the resolver.
- [x] `notebooks/06_end_to_end_cython_replay.ipynb` stops duplicating Python and
  Cython product paths unless kept explicitly as a parity notebook.
**Dependencies**:
D1, D2.
**Notes**:
Low-level queue/batch notebooks can keep direct Cython imports when they are
explicitly about internals.

## D4: Documentation And Migration Guidance
**Outcome**:
README and inline notebook wording explain that Cython is the preferred product
backend and Python is the reference fallback.
**Demo**:
Manual README review plus relevant doctest-like import snippets in tests.
**Acceptance Checks**:
- [x] README shows `run_strategy_loop(..., backend="auto")` as default usage.
- [x] README documents `backend="cython"` and `backend="python"` semantics.
- [x] Legacy `run_replay` is described as reference/low-level rather than the
  primary path.
**Dependencies**:
D1.
**Notes**:
Avoid over-documenting implementation details in the main usage section.

## D5: Full Validation Gate
**Outcome**:
All updated source, tests, docs, and notebooks pass the repository validation
surface.
**Demo**:
`scripts/build_cython.sh`
`scripts/test_full_coverage.sh`
`scripts/run_reproducible_perf.sh`
**Acceptance Checks**:
- [x] Cython build succeeds.
- [x] Full test and branch coverage gate passes.
- [x] Reproducible benchmark script still runs and records backend choice.
- [x] No stale manual hybrid examples remain in product notebooks.
**Dependencies**:
D1, D2, D3, D4.
**Notes**:
Benchmark output should identify the resolved backend where practical.
