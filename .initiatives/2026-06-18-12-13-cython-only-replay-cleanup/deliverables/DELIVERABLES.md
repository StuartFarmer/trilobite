# Deliverables

## D1: Neutral Replay Configuration
**Outcome**:
`QueueConfig` is available without importing the Python book implementation.
**Demo**:
`python -c "from trilobite_sim.config import QueueConfig; print(QueueConfig())"`
**Acceptance Checks**:
- [x] Product modules import `QueueConfig` from a neutral module.
- [x] `trilobite_sim.book` is not imported by Cython product resolver code.
**Dependencies**:
None.
**Notes**:
This is the foundation for making Python replay implementation deletion-ready.

## D2: Typed Cython Product Resolver
**Outcome**:
Product replay APIs resolve only to `CythonTypedReplayEngine` or an injected
backend instance; Python fallback mode is removed from product behavior.
**Demo**:
`python -c "from trilobite_sim.engine import create_replay_engine; print(type(create_replay_engine()).__name__)"`
**Acceptance Checks**:
- [x] `backend="python"` is no longer accepted by product resolver APIs.
- [x] Missing Cython raises a clear actionable backend/build error.
- [x] `backend="auto"` either maps to typed Cython or is retired in favor of
  direct typed Cython default behavior.
**Dependencies**:
D1.
**Notes**:
The product path should fail loudly if the Cython extension is unavailable.

## D3: Legacy Object Cython Backend Removed
**Outcome**:
`CythonReplayEngine` is removed from Cython source, exports, tests, docs,
examples, notebooks, and benchmarks.
**Demo**:
`python -c "import trilobite_sim_cython as c; assert not hasattr(c, 'CythonReplayEngine')"`
**Acceptance Checks**:
- [x] No source reference remains to `CythonReplayEngine` outside historical
  initiative notes.
- [x] `CythonTypedReplayEngine` owns the object replay backend contract.
- [x] Cython rebuild succeeds after removal.
**Dependencies**:
D1, D2.
**Notes**:
Generated extension artifacts need a clean rebuild during validation.

## D4: Backend-First Replay API
**Outcome**:
`run_replay` no longer requires `book=MarketReplayBook`, or all product callers
are migrated to `run_strategy_loop` and `run_replay` is removed/deprecated.
**Demo**:
`pytest tests/test_strategy_loop.py tests/test_cython_backend_contract.py -q`
**Acceptance Checks**:
- [x] Product replay code does not instantiate `MarketReplayBook`.
- [x] Strategy callbacks receive `EngineStateView` over typed Cython state.
- [x] Output-ledger behavior remains unchanged for actions and responses.
**Dependencies**:
D2, D3.
**Notes**:
This is the main public API migration.

## D5: Cython-Only Test And Artifact Surface
**Outcome**:
Tests, benchmarks, notebooks, examples, README, and docs use typed Cython as
canonical and no longer require Python replay implementation for product
validation.
**Demo**:
`scripts/test_full_coverage.sh`
**Acceptance Checks**:
- [x] Replay behavior tests use golden fixtures, typed Cython snapshots, and
  lean output assertions instead of Python replay-oracle comparisons.
- [x] Main benchmark harness reports typed Cython product cases without Python
  replay cases in the default suite.
- [x] Product notebooks execute without `backend='python'` or
  `MarketReplayBook`.
**Dependencies**:
D1, D2, D3, D4.
**Notes**:
Python dataclass models, event adapters, outputs, and analyzers may remain.

## D6: Deletion-Readiness Guardrail
**Outcome**:
The final codebase has automated and documented checks showing that product
replay can run without Python matcher implementation imports.
**Demo**:
`rg -n "PythonReplayEngine|MarketReplayBook|CythonReplayEngine|BookStateView|backend=['\\\"]python" src tests examples benchmarks notebooks README.md docs`
**Acceptance Checks**:
- [x] Guardrail scan has no product-path hits.
- [x] Full pytest and full coverage pass after a clean Cython rebuild.
- [x] Any remaining Python reference code is clearly non-product or removed.
**Dependencies**:
D1, D2, D3, D4, D5.
**Notes**:
This deliverable is the final readiness gate, not a replacement for tests.
