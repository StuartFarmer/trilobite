# Analysis Report: Canonical Cython Backend

## Executive Summary
- Highest impact: `run_strategy_loop` currently defaults to Python even though
  Cython is the intended product backend.
- High impact: `run_replay` keeps a raw `MarketReplayBook` path alive as a
  first-class example path, bypassing the backend contract entirely.
- Medium impact: notebooks still teach manual Cython availability checks and
  hybrid Python/Cython paths instead of a single backend resolver.
- Medium impact: tests prove parity, but they do not yet assert the intended
  backend selection policy.
- Lower impact: README documents Cython build and benchmarks, but not the
  product backend policy.

## Findings

### 1. Strategy loop defaults to Python instead of the product backend
- Evidence: `src/trilobite_sim/replay.py` imports `PythonReplayEngine` directly
  and sets `backend = engine or PythonReplayEngine()` in `run_strategy_loop`.
- Impact: Product users get the slower reference backend by default even when
  Cython is built.
- Recommendation: Add a backend resolver and make `run_strategy_loop` default
  to `backend="auto"`, preferring `CythonTypedReplayEngine`.
- Risk: Runtime defaults change when Cython is available; tests must assert the
  selected backend and fallback behavior.

### 2. The existing backend protocol is the right abstraction point
- Evidence: `src/trilobite_sim/engine.py` defines `ReplayEngineBackend` with
  `apply_market_event`, `apply_event`, `apply_order_action`, `snapshot`, and
  `view`.
- Impact: The architecture already has a clean insertion point for `auto`,
  `cython`, and `python` selection without rewriting matching logic.
- Recommendation: Keep the protocol and add resolver helpers near the engine
  contract rather than spreading import fallbacks through replay code.
- Risk: Cython classes must satisfy `view()` consistently for strategy usage;
  tests should exercise the resolver through `run_strategy_loop`, not only
  direct instantiation.

### 3. `run_replay` bypasses the backend contract
- Evidence: `run_replay` requires a `MarketReplayBook` and uses private
  `_apply_market_event` / `_apply_order_action` helpers. Tests in
  `tests/test_replay_loop.py` and notebooks `04` and `06` still use it.
- Impact: There are two replay APIs with different architecture stories:
  one backend-oriented and one book-oriented.
- Recommendation: Treat `run_replay` as legacy/reference-only in docs and
  migrate product examples/tests to `run_strategy_loop`.
- Risk: Removing it outright would create unnecessary churn. The safer first
  step is documentation and notebook migration, plus tests that keep legacy
  behavior isolated.

### 4. Notebooks present hybrid manual paths as user-facing workflow
- Evidence: notebooks `02`, `03`, `04`, `05`, and `06` use
  `importlib.util.find_spec('trilobite_sim_cython.queue_backend')`; notebook
  `04` is explicitly titled around replay loop and backend paths; notebook `08`
  imports `PythonReplayEngine` directly for the lean output demo.
- Impact: Users learn to reason about implementation variants instead of using
  one canonical backend policy.
- Recommendation: Update product notebooks to use `backend="auto"` or
  `backend="cython"` and move manual Cython imports to backend internals,
  parity notebooks, or low-level appendix material.
- Risk: Notebooks can become stale if not executed after migration.

### 5. Existing tests are parity-heavy but policy-light
- Evidence: `tests/test_cython_backend_contract.py` compares Cython engines to
  Python, while `tests/test_strategy_loop.py` passes explicit
  `PythonReplayEngine` instances in multiple tests.
- Impact: The test suite can prove equivalence but still miss a regression
  where `auto` stops preferring Cython or strict `cython` silently falls back.
- Recommendation: Add focused resolver tests and update strategy-loop tests to
  cover `auto`, `python`, `cython`, and injected engine modes.
- Risk: Cython-available and Cython-missing environments need separate coverage
  using monkeypatch/import simulation to avoid relying only on local build
  state.

## Quick Wins
- Add `create_replay_engine()` and `resolve_replay_backend()` helpers.
- Change `run_strategy_loop` to use `backend="auto"` by default.
- Add tests for explicit `backend="python"` and invalid backend names.
- Update notebook `08` to stop constructing `PythonReplayEngine` directly.

## Medium Changes
- Add robust tests for Cython-preferred `auto` selection and fallback when the
  extension import fails.
- Migrate product-facing notebooks away from direct Cython import checks.
- Update README with backend policy and recommended usage.
- Reframe `run_replay` as legacy/reference in docs and tests.

## High-Risk Decisions
- Whether to eventually deprecate `run_replay` formally.
- Whether `CythonTypedReplayEngine` fully replaces `CythonReplayEngine` as the
  only Cython product backend.
- Whether missing Cython in production should be warning-level fallback or hard
  failure. This initiative should use fallback for `auto` and hard failure for
  `cython`.

## Guardrails
- Do not remove Python reference behavior.
- Do not delete parity tests; retarget them where needed.
- Keep the simulator output contract unchanged.
- Keep direct Cython batch APIs available for benchmarks and low-level tests.
- Every notebook updated for product usage should execute after edits.
