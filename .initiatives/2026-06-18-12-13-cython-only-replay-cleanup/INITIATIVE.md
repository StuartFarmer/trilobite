# Initiative: Cython-Only Replay Cleanup

**Status**: DONE

## Stack
- Language: Python with Cython extension modules.
- Package manager: `uv` is used by repo scripts and validation commands.
- Test runner: `pytest`, configured through `pyproject.toml`.
- Build: Cython extension build through `cython/setup.py`.
- UI: notebooks and examples only; no application UI.
- CI: no `.github/workflows` were found in the repo.

## Goal

Make `CythonTypedReplayEngine` the single canonical product replay backend and
remove the legacy `CythonReplayEngine` surface. Product code, tests,
benchmarks, examples, and notebooks should no longer depend on the Python book
implementation for replay execution.

## Problem Statement

The repo currently presents Cython as the product backend, but several product
surfaces still depend on Python replay objects or Python fallback semantics.
`run_replay` bypasses the backend contract with a raw `MarketReplayBook`,
`run_strategy_loop` still accepts `PythonReplayEngine`, `QueueConfig` lives in
`book.py`, and the optional Cython package still exports both
`CythonReplayEngine` and `CythonTypedReplayEngine`.

That means the system is not yet deletion-ready for the Python implementation.
If the Python book and queue implementation were removed today, tests,
benchmarks, examples, docs, and some runtime imports would fail.

## Success Definition

- `CythonReplayEngine` is removed from source, exports, tests, notebooks, docs,
  and benchmarks.
- `CythonTypedReplayEngine` is the only Cython replay backend used by product
  replay APIs.
- Product replay APIs no longer require `MarketReplayBook`,
  `PythonReplayEngine`, or `BookStateView`.
- `QueueConfig` is available without importing the Python book implementation.
- Tests that validate replay behavior use golden fixtures, Cython typed state,
  or output-ledger assertions rather than Python matcher-oracle execution.
- Full test and coverage validation pass after rebuilding the Cython extension.

## Non-Goals
- Redesigning the lean output ledger schema.
- Designing new analyzers.
- Adding new market-data formats.
- Optimizing deeper Cython storage layouts beyond removing the legacy backend.
- Reintroducing Rust or any hybrid compiled backend.

## Constraints
- Preserve the strategy-facing API shape: `apply_event`, `apply_market_event`,
  `apply_order_action`, `snapshot`, `best_bid`, `best_ask`, and `view`.
- Keep notebooks and examples runnable against repo data.
- Keep generated or build artifacts out of the final implementation diff unless
  the repo intentionally tracks them.
- Maintain the existing pytest coverage discipline.
- Avoid leaving Python fallback paths in product code after this cleanup.

## Assumptions
- `CythonTypedReplayEngine` is the desired product backend.
- Python strategy objects may still exist; the cleanup target is the Python
  replay implementation, not all Python orchestration.
- Python dataclasses in `events.py`, lean outputs, adapters, and analyzers can
  remain as public data/model layers.
- A missing Cython extension should be a build/setup failure for product replay,
  not a transparent fallback to Python replay.

## Risk Posture

Medium-high. The work removes compatibility surfaces and changes test oracles.
The largest risks are hidden notebook/example dependencies on `run_replay`,
behavioral drift while removing Python-oracle tests, and accidental loss of
coverage for edge cases that were only asserted against `MarketReplayBook`.

## Outcome
Completed. The product replay path resolves to typed Cython, the legacy
`CythonReplayEngine` surface is removed, `run_replay` is backend-first, product
examples/notebooks/docs/benchmarks use Cython, and full pytest plus 100%
coverage validation pass after a Cython rebuild.
