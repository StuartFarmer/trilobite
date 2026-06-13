# W1: Parallel Backend Shell

**Status**: DONE
**Entry**:
Python reference backend and optional Cython package already exist.
**Exit**:
A Cython backend shell exists in parallel, tests skip cleanly when unbuilt, and
the Python reference path remains untouched.
**Parallelization**:
2 parallel tracks: Track A = backend surface and import/skip path; Track B =
fixture contract harness. Join on no-Cython default validation.
**Deliverables**:
D1

## Tickets
- S1.1-cython-backend-surface.md
- S1.2-optional-contract-test-harness.md
- S1.3-build-surface-registration.md
- S1.4-no-replacement-guardrails.md

## Exit Criteria
- [x] Cython backend imports only when built and skips otherwise.
- [x] Backend shell matches `ReplayEngineBackend` method names.
- [x] Default Python suite passes without Cython.
- [x] Existing Python engine/book/queue files are not replaced.

## Working Notes
- 2026-06-12: Added the parallel Cython queue backend and optional contract
  tests. Validation passed:
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
  and `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`.
