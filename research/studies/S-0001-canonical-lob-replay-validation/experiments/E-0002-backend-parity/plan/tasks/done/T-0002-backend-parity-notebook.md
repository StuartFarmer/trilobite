---
id: S-0001/E-0002/T-0002
type: ticket
tag: backend-parity-notebook
title: Execute backend parity notebook
description: Compare PythonReplayEngine, CythonReplayEngine, and CythonTypedReplayEngine on the parity scenario matrix.
study_id: S-0001
experiment_id: E-0002
local_id: T-0002
status: done
---

# T-0002 - Execute Backend Parity Notebook

## Scientific Role

This ticket produces the primary E-0002 evidence surface: exact backend
equivalence comparisons.

## Research Context

The compiled backend is intended to replace slower paths. This ticket tests
whether that replacement preserves observable replay semantics.

## Inputs

- Scenario matrix from T-0001.
- Python and Cython backend classes.

## Outputs

- Comparison rows for every scenario/backend pair.
- Summary JSON artifact.

## Work Surface

- `0001_backend_parity.ipynb`
- `artifacts/backend_parity_summary.json`

## Scope

In:
- Backend import/build verification.
- Fill equality.
- Snapshot equality.

Out:
- Performance benchmarking.
- Independent oracle validation.
- L2 model critique.

## Touchpoints

Modify:
- `0001_backend_parity.ipynb`

Create:
- `artifacts/backend_parity_summary.json`

## Implementation Plan

1. Import backends.
2. Execute each scenario in timestamp order.
3. Normalize fills and snapshots.
4. Compare every Cython backend against Python.
5. Write JSON summary artifact.

## Acceptance Criteria

- [x] Cython object backend is included.
- [x] Cython typed backend is included.
- [x] Every comparison records fills and snapshots.
- [x] Every comparison passes or records exact mismatch details.
- [x] Summary artifact is written.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert `failed_count == 0`.
- Assert summary artifact exists and reports supported status.

## Demo / Proof Artifact

- Notebook comparison table.
- `artifacts/backend_parity_summary.json`

## Dependencies

- T-0001 scenario matrix.
- Built Cython extensions.

## Environment And Dependencies

- Cython extension modules must be importable.
- If missing, build with `UV_CACHE_DIR=.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace`.

## Risks And Blockers

- Environment may not have Cython extension modules built.
- A compiled backend may intentionally lack a scenario surface; that must be
  documented rather than silently skipped.

## Working Notes

- Expanded from approved E-0002 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Built Cython backend extensions in place for validation.
- 2026-06-17: Executed terminal notebook successfully; 14/14 backend comparisons passed and summary artifact was written.
