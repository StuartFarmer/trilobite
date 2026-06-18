---
id: S-0001/E-0003/T-0001
type: ticket
tag: queue-assumption-scenarios
title: Define queue assumption scenarios
description: Define deterministic scenarios for placement and cancel-assumption queue tracing.
study_id: S-0001
experiment_id: E-0003
local_id: T-0001
status: done
---

# T-0001 - Define Queue Assumption Scenarios

## Scientific Role

This ticket defines the deterministic scenarios used to validate that L2 queue
assumptions explain fills and snapshots.

## Research Context

The experiment must show how `placement_ahead_fraction` and
`optimistic_cancel_probability` affect queue state and fills. The scenario
matrix is the evidence boundary.

## Inputs

- E-0003 context and plan.
- `MarketReplayBook` queue configuration semantics.

## Outputs

- Scenario definitions in `0001_l2_queue_assumptions.ipynb`.
- Required assumption coverage assertion.

## Work Surface

- `0001_l2_queue_assumptions.ipynb`

## Scope

In:
- Synthetic depth/order/trade scenarios.
- Expected final fills and snapshots.

Out:
- External market data.
- Statistical inference.
- Real exchange queue-truth claims.

## Touchpoints

Create:
- `0001_l2_queue_assumptions.ipynb`

## Implementation Plan

1. Define placement-ahead scenarios.
2. Define optimistic-cancel scenarios.
3. Record expected final fills and snapshots.
4. Assert required assumption coverage.

## Acceptance Criteria

- [x] Placement sweep includes `0.0`, `0.5`, and `1.0`.
- [x] Cancel sweep includes `0.0`, `0.5`, and `1.0`.
- [x] Each scenario has expected fills and expected final snapshots.
- [x] Scenario definitions are visible in notebook cells.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert required assumption coverage.

## Demo / Proof Artifact

- Scenario matrix in terminal notebook.

## Dependencies

- E-0002 result supported.

## Environment And Dependencies

- Python 3 with local `src/` import path.

## Risks And Blockers

- Expected outputs must be derived from the declared assumption, not copied from
  actual runner output after the fact.

## Working Notes

- Expanded from approved E-0003 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Created scenario matrix in terminal notebook and validated required assumption coverage.
