# Plan: Cython-Only Replay Cleanup

**Status**: DONE

**Stack**:
Python package with Cython extension modules, pytest, uv-driven build/test
commands, notebooks/examples as user-facing artifacts.
**Created**:
2026-06-18 12:13 Europe/Madrid

## Summary
- Deliverables: D1 neutral config, D2 typed Cython resolver, D3 remove
  `CythonReplayEngine`, D4 backend-first replay API, D5 Cython-only test and
  artifact surface, D6 deletion-readiness guardrail.
- Waves: 4.
- Tickets: 13.
- Completed: 4 waves, 13 tickets.

## Execution Order
1. W1 Config And Backend Resolver
2. W2 Remove Legacy Cython Backend
3. W3 Product Surface Migration
4. W4 Validation And Deletion Readiness

## Wave Detail
- W1 is sequential because config extraction must happen before resolver and
  state-view imports can be cleaned.
- W2 removes `CythonReplayEngine` first, then splits into test migration and
  state-view completeness.
- W3 migrates runtime API first, then tests, notebooks/examples, and
  docs/benchmarks can proceed in parallel.
- W4 is sequential validation to avoid stale generated Cython artifacts masking
  missing imports or removed symbols.

## Validation Commands
- Build Cython from `cython/`:
  `UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace`
- Focused backend validation:
  `pytest tests/test_cython_backend_contract.py tests/test_engine_backend_contract.py tests/test_strategy_loop.py -q`
- Full validation:
  `pytest -q`
- Coverage validation:
  `scripts/test_full_coverage.sh`
- Guardrail scan:
  `rg -n "PythonReplayEngine|MarketReplayBook|CythonReplayEngine|BookStateView|backend=['\\\"]python" src tests examples benchmarks notebooks README.md docs`

## Links
- `INITIATIVE.md`
- `REPORT.md`
- `deliverables/DELIVERABLES.md`
- `waves/done/`
- `tasks/done/`
