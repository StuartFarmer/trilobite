# Initiative: Canonical Cython Backend

## Stack
- Language: Python with optional Cython extension modules.
- Package manager: uv through project scripts; no package dependencies declared in `pyproject.toml`.
- Test runner: pytest configured by `pyproject.toml`.
- Build: `scripts/build_cython.sh` wraps `cython/setup.py build_ext --inplace`.
- UI: Jupyter notebooks under `notebooks/`.
- CI: No repository workflow found in the checked tree.

## Goal

Make the typed Cython replay backend the preferred product path while retaining
the Python backend as a reference fallback. The public replay API should expose
a backend concept with `auto`, `cython`, and `python` modes, where `auto`
selects Cython first and falls back to Python only when Cython is unavailable.

## Problem Statement

The codebase already proves Python, Cython object, and Cython typed replay paths
are behaviorally equivalent on the tested mechanics, but the runtime API and
notebooks still present multiple paths as equal. `run_strategy_loop` defaults to
`PythonReplayEngine`, `run_replay` bypasses the backend contract with a raw
`MarketReplayBook`, and notebooks/tests still instantiate Python and Cython
paths directly for product examples.

This leaves the project with a validated fast backend but no single canonical
product path.

## Success Definition

The default replay path uses a resolver that prefers `CythonTypedReplayEngine`
when available and falls back to `PythonReplayEngine` otherwise. Tests cover the
resolver behavior, explicit backend modes, fallback behavior, and strategy-loop
integration. Notebooks and docs present the backend concept as the product API,
while lower-level hybrid path notebooks are narrowed to reference/parity
material or removed from the main flow.

## Non-Goals

- Delete the Python reference implementation.
- Remove all Cython parity tests.
- Change the lean output data structures.
- Expand analyzer behavior.
- Rework Cython internals or matching semantics.

## Constraints

- Cython remains optional at import time because extension modules may not be
  built in a fresh source checkout.
- Python reference behavior must remain available for debugging and fallback.
- Existing parity evidence should remain enforceable in tests.
- Notebooks should avoid teaching multiple equal product paths after the backend
  resolver exists.
- The worktree already contains unrelated in-progress analyzer/research changes;
  this initiative should not revert them.

## Assumptions

- `CythonTypedReplayEngine` is the preferred product backend because it is the
  typed Cython path and has parity coverage.
- `CythonReplayEngine` remains useful as a compatibility/parity test backend but
  should not be the public default product backend.
- `run_strategy_loop` is the right long-term public replay entry point because
  it already works against a backend-like engine.
- `run_replay` can remain as a legacy/reference API during this initiative, but
  notebooks and docs should stop positioning it as the main path.

## Risk Posture

Moderate. The implementation should be small, but the blast radius includes API
typing, tests, notebooks, and user-facing examples. The highest risk is a
silent change in default runtime behavior when Cython is built, so resolver
tests and parity tests must be explicit.

## Next Step

Execute the planning artifacts in this initiative.
