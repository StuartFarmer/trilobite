---
id: S-0001/E-0002
type: experiment
tag: backend-parity
title: Python/Cython backend parity
description: Test whether Python, Cython object, and Cython typed replay backends produce identical fills and final book states.
study_id: S-0001
local_id: E-0002
status: expanded
---

# E-0002 - Python/Cython Backend Parity

## Posit

P-0002 - Backend Equivalence.

## Claim

Python and Cython replay backends produce identical fills and final book states
for the same event/action streams.

## What We Are Testing

This experiment tests whether the compiled replay surfaces preserve the
observable semantics validated in E-0001. The comparison covers:

- Python `PythonReplayEngine`
- Cython `CythonReplayEngine`
- Cython `CythonTypedReplayEngine`

Each backend receives the same market events and strategy/order actions in
timestamp order. Fills and final snapshots are normalized and compared exactly.

## Why It Matters

The user wants the Cython backend to be the high-performance canonical replay
path. That is only defensible if the compiled backends match the Python
reference semantics on the same mechanics and lifecycle surfaces.

## What This Will Tell Us

At the end of E-0002, we will know whether the Cython object and typed backends
match Python for a deterministic parity matrix. This does not yet validate L2
queue assumptions; it validates backend equivalence under declared inputs.

## Minimum Evidence

- Terminal notebook with scenario definitions, backend execution, normalized
  fills, normalized snapshots, and exact comparison rows.
- Summary JSON artifact with pass/fail metrics.
- Structured result record.

## Would Weaken Or Falsify If

- Any Cython backend emits a fill mismatch against Python.
- Any Cython backend emits a final snapshot mismatch against Python.
- A backend is unavailable and the environment cannot build/import it.
- The parity matrix omits lifecycle operations that Cython claims to support.

## Dependencies

- E-0001 result: supported.
- Built Cython queue backend extensions.
- Existing backend contract objects.

## Stop / Continue / Branch Gates

- Continue to E-0003 only if both Cython backends match Python exactly for every
  scenario.
- Stop and repair if a compiled backend diverges on a supported operation.
- Branch if a backend intentionally does not support a scenario; document the
  unsupported surface before continuing.

## Expected Deliverables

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
