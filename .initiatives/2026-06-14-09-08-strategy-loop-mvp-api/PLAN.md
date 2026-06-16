# Plan: Strategy Loop MVP API

**Stack**:
Python package under `src/`, optional Cython extensions under `cython/`, tests under `tests/`, docs under `docs/`.
**Created**:
2026-06-14 09:08 CEST

## Summary
- Deliverables: 5
- Waves: 5
- Tickets: 16

## Execution Order
1. W1: Event And Action Primitives
2. W2: Read-Only State View
3. W3: Generic Event Facade
4. W4: Strategy Lifecycle Loop
5. W5: Compatibility, Docs, Validation

## Wave Parallelism
- W1 has two parallel tracks for event primitives and action normalization, then a compatibility join.
- W2 is sequential because the state-view contract and implementation share public API touchpoints.
- W3 has two parallel tracks for adapters and engine facade, then parity tests.
- W4 is sequential because strategy protocol and loop orchestration share the central call path.
- W5 can split docs, examples, and Cython guard checks before final validation.

## Validation Commands
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- If Cython sources change: from `cython/`, `UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace`

## Links
- `INITIATIVE.md`
- `REPORT.md`
- `deliverables/DELIVERABLES.md`
- `waves/todo/`
- `tasks/todo/`

