---
id: S-0001/E-0001/T-0002
type: ticket
tag: oracle-comparison-notebook
title: Implement oracle comparison notebook
description: Implement a notebook-local independent LOB oracle and compare its fills and snapshots against Trilobite for each scenario.
study_id: S-0001
experiment_id: E-0001
local_id: T-0002
status: done
---

# T-0002 - Implement Oracle Comparison Notebook

## Scientific Role

This ticket produces the primary evidence surface for P-0001: independent oracle
execution versus Trilobite execution.

## Research Context

The notebook must visibly implement the oracle and comparison logic. It must not
hide the proof in a script or reusable module. The oracle exists only to test
whether Trilobite matches canonical LOB mechanics on deterministic exact-queue
cases.

## Inputs

- Scenario matrix from T-0001.
- Trilobite `MarketReplayBook`, `QueueConfig`, and typed events/actions.

## Outputs

- Oracle implementation cells.
- Trilobite adapter execution cells.
- Comparison rows for fills and final snapshots.
- Summary artifact JSON.

## Work Surface

- `experiments/E-0001-lob-oracle-validation/0001_lob_oracle_validation.ipynb`
- `experiments/E-0001-lob-oracle-validation/artifacts/lob_oracle_validation_summary.json`

## Scope

In:
- Notebook-local independent oracle.
- Exact fill comparison.
- Exact final snapshot comparison.
- JSON summary artifact.

Out:
- Cython backend parity.
- L2 queue model validation.
- Claim acceptance or conclusion promotion.

## Touchpoints

Modify:
- `0001_lob_oracle_validation.ipynb`

Create:
- `artifacts/lob_oracle_validation_summary.json`

## Implementation Plan

1. Implement notebook-local oracle state and operation handlers.
2. Implement Trilobite scenario runner.
3. Normalize fills and snapshots from both paths.
4. Build comparison rows with expected and actual outputs.
5. Assert all rows pass.
6. Write summary JSON artifact.

## Acceptance Criteria

- [x] Oracle code is visible in notebook cells.
- [x] Trilobite runner code is visible in notebook cells.
- [x] Every scenario has normalized oracle and Trilobite fills.
- [x] Every scenario has normalized oracle and Trilobite snapshots.
- [x] Every scenario has pass/fail comparison fields.
- [x] Summary artifact is written.

## Validation / Test Plan

- Execute all notebook code cells through Python.
- Assert `failed_count == 0`.
- Assert summary artifact exists and reports supported status.

## Demo / Proof Artifact

- Notebook comparison table.
- `artifacts/lob_oracle_validation_summary.json`

## Dependencies

- T-0001 scenario matrix.

## Environment And Dependencies

- Python 3 with local `src/` import path.
- No external packages required.

## Risks And Blockers

- The independent oracle must remain simple and auditable.
- If a divergence appears, the ticket must stop with evidence rather than
  silently changing scenario definitions.

## Working Notes

- Expanded from approved E-0001 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Executed notebook cells successfully; all 7 scenarios matched and summary artifact was written.
