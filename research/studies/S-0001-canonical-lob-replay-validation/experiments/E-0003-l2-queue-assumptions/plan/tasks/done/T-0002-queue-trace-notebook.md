---
id: S-0001/E-0003/T-0002
type: ticket
tag: queue-trace-notebook
title: Execute queue trace notebook
description: Run L2 queue assumption scenarios step by step and compare actual fills/snapshots to expected model behavior.
study_id: S-0001
experiment_id: E-0003
local_id: T-0002
status: done
---

# T-0002 - Execute Queue Trace Notebook

## Scientific Role

This ticket produces the primary E-0003 evidence surface: queue-state traces
showing how configured assumptions generate fills.

## Research Context

L2 replay cannot know true queue position. This notebook must demonstrate that
the simulator's modeled position is deterministic and auditable under explicit
configuration.

## Inputs

- Queue assumption scenarios from T-0001.
- `MarketReplayBook` and typed event/action classes.

## Outputs

- Trace rows before and after each step.
- Exact scenario comparison rows.
- Summary JSON artifact.

## Work Surface

- `0001_l2_queue_assumptions.ipynb`
- `artifacts/l2_queue_assumption_summary.json`

## Scope

In:
- Snapshot tracing.
- Fill tracing.
- Expected-vs-actual comparison.

Out:
- Backend parity.
- External market data.
- Real exchange queue realism conclusion.

## Touchpoints

Modify:
- `0001_l2_queue_assumptions.ipynb`

Create:
- `artifacts/l2_queue_assumption_summary.json`

## Implementation Plan

1. Implement step executor with before/after snapshots.
2. Run each scenario.
3. Normalize fills and snapshots.
4. Compare to expected outputs.
5. Write summary artifact.

## Acceptance Criteria

- [x] Trace rows include before and after snapshots.
- [x] Trace rows include fills emitted by each step.
- [x] Every scenario compares actual fills and snapshots to expected values.
- [x] Summary artifact is written.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert `failed_count == 0`.
- Assert summary artifact exists and reports supported status.

## Demo / Proof Artifact

- Terminal notebook trace table.
- `artifacts/l2_queue_assumption_summary.json`

## Dependencies

- T-0001 scenario matrix.

## Environment And Dependencies

- Python 3 with local `src/` import path.

## Risks And Blockers

- A mismatch may reveal a bug or a poorly documented assumption.

## Working Notes

- Expanded from approved E-0003 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Initial trace exposed a hand-derived expected snapshot error for `optimistic_cancel_probability=0.5`; corrected expected remaining back-of-queue market quantity to 3.
- 2026-06-17: Executed terminal notebook successfully; 6/6 scenarios passed and 21 trace rows were written to the summary artifact.
