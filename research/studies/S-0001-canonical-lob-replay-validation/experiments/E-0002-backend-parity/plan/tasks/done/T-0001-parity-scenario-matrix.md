---
id: S-0001/E-0002/T-0001
type: ticket
tag: parity-scenario-matrix
title: Define backend parity scenario matrix
description: Define deterministic scenarios for comparing Python and Cython replay backends.
study_id: S-0001
experiment_id: E-0002
local_id: T-0001
status: done
---

# T-0001 - Define Backend Parity Scenario Matrix

## Scientific Role

This ticket defines the deterministic replay scenarios used to test backend
equivalence.

## Research Context

E-0002 is only valid if the matrix touches the operations the compiled backends
claim to support. It should include E-0001 mechanics plus backend lifecycle edge
cases.

## Inputs

- E-0002 context and plan.
- E-0001 scenario coverage.
- Existing Cython backend contract surfaces.

## Outputs

- Scenario definitions in `0001_backend_parity.ipynb`.
- Required mechanic coverage assertion.

## Work Surface

- `experiments/E-0002-backend-parity/0001_backend_parity.ipynb`

## Scope

In:
- Synthetic deterministic event/action streams.
- Scenarios runnable through backend contract methods.

Out:
- Independent oracle validation.
- L2 queue assumption conclusions.
- Claim promotion.

## Touchpoints

Create:
- `0001_backend_parity.ipynb`

## Implementation Plan

1. Define scenario operation vocabulary.
2. Define scenarios for passive fill, ask-side fill, market sweep, cancel,
   reduce/replace, book reductions, and no-fill edge path.
3. Assert required mechanics are present.

## Acceptance Criteria

- [x] Notebook contains deterministic parity scenarios.
- [x] Scenarios cover required mechanics from the plan.
- [x] Scenario operations can be executed by all backend contract classes.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert required mechanics coverage.

## Demo / Proof Artifact

- Scenario matrix cell in terminal notebook.

## Dependencies

- E-0001 result supported.

## Environment And Dependencies

- Python 3 with local `src/` import path.

## Risks And Blockers

- A scenario may use an operation unsupported by one compiled backend.

## Working Notes

- Expanded from approved E-0002 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Created scenario matrix in terminal notebook and validated required mechanic coverage.
