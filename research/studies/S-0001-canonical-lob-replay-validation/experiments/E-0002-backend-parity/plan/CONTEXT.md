---
id: S-0001/E-0002/PLAN
type: experiment_plan
tag: backend-parity
title: Python/Cython backend parity plan
description: Plan for exact parity comparison across Python and Cython replay backends.
study_id: S-0001
experiment_id: E-0002
status: expanded
---

# Plan

## Scientific Claim

The Cython object backend and typed Cython backend are observationally
equivalent to the Python replay backend for deterministic replay scenarios.

## Data Requirements

No external data is required. The experiment uses synthetic deterministic event
and action streams, including the core mechanics validated by E-0001 plus
additional backend lifecycle surfaces.

## Methods

1. Define a backend parity scenario matrix.
2. Import Python, Cython object, and Cython typed backends.
3. Execute each scenario through all available target backends.
4. Normalize fills and final snapshots.
5. Compare Cython outputs exactly against Python outputs.
6. Write a machine-readable summary artifact and structured result.

## Environment And Dependencies

The Cython backend must be built and importable. If imports fail, build with:

```bash
UV_CACHE_DIR=.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace
```

Notebook validation may be run directly through Python from the repo root after
extensions are available.

## Test Design

The parity matrix must include:

- passive maker fill behind market queue
- ask-side maker fill
- market order sweep
- reduce/replace lifecycle
- cancel before trade
- public book reductions with modeled cancel probability
- empty/no-fill edge path

## Metrics

- `scenario_count`
- `backend_count`
- `comparison_count`
- `passed_count`
- `failed_count`
- per-scenario per-backend `fills_match`
- per-scenario per-backend `snapshots_match`

## Significance Or Validity Criteria

E-0002 supports P-0002 only if every comparison has exact fill equality and
exact snapshot equality.

## Support Criteria

- Cython object backend is importable.
- Cython typed backend is importable.
- `failed_count == 0`.
- every comparison has `fills_match == True`.
- every comparison has `snapshots_match == True`.

## Dismissal Criteria

- any fill mismatch;
- any snapshot mismatch;
- backend import/build failure that prevents real validation;
- unsupported scenario silently excluded from the result.

## Reproducibility Evidence

- Terminal notebook contains scenario definitions, backend execution, comparison
  logic, and structured result construction.
- Summary artifact is written by the notebook.
- Result Markdown links notebook and artifact.

## Notebook-First Implementation Rule

The experiment notebook is the primary evidence surface. Do not hide parity
logic in an external script or experiment-local `src/`.

## Robustness And Failure Checks

- Compare both fills and snapshots.
- Preserve mismatch rows in the summary artifact if any failure occurs.
- Check both Cython backends, not only the object backend.
- Require exact equality; no tolerance is needed for integer prices and sizes.

## Expected Outputs

- Evidence notebook sequence:
  - `0001_backend_parity.ipynb`
- Terminal notebook rule: highest-numbered notebook unless the result says
  otherwise.
- Structured result:
  - `results/R-0001.md`
- Optional experiment artifacts:
  - `artifacts/backend_parity_summary.json`
- Study-level critique:
  - pending.
- Study-level conclusion:
  - pending.
- Study-level next posits:
  - continue to E-0003 if supported.
- Study-level graph record:
  - pending conclusion layer.
- Final study demo contribution:
  - backend parity table and summary status.
