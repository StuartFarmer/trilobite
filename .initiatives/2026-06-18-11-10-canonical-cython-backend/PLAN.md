# Plan: Canonical Cython Backend

**Stack**:
Python package with optional Cython extension modules, pytest, uv-backed
scripts, and Jupyter notebooks.
**Created**:
2026-06-18 11:10 Europe/Madrid

## Summary
- Deliverables: 5
- Waves: 3
- Tickets: 11

## Execution Order
1. W1: Backend Resolver API
2. W2: Tests And Parity Policy
3. W3: Notebooks Docs Validation

## Links
- `INITIATIVE.md`
- `REPORT.md`
- `deliverables/DELIVERABLES.md`
- `waves/todo/`
- `tasks/todo/`

## Validation Commands

Focused validation during implementation:

```bash
UV_CACHE_DIR=.uv-cache uv run --python 3.14 --with pytest pytest tests/test_strategy_loop.py tests/test_engine_backend_contract.py -q
UV_CACHE_DIR=.uv-cache uv run --python 3.14 --with pytest pytest tests/test_cython_backend_contract.py tests/test_lifecycle_replay_fixtures.py -q
```

Final validation:

```bash
scripts/build_cython.sh
scripts/test_full_coverage.sh
scripts/run_reproducible_perf.sh
git diff --check
```
