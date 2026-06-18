---
id: S-0001/E-0001/T-0001
type: ticket
tag: scenario-matrix
title: Define LOB oracle scenario matrix
description: Define deterministic L3-style scenarios that cover core LOB mechanics for independent oracle comparison.
study_id: S-0001
experiment_id: E-0001
local_id: T-0001
status: done
---

# T-0001 - Define LOB Oracle Scenario Matrix

## Scientific Role

This ticket defines the evidence cases for P-0001. Without a scenario matrix,
the experiment cannot claim meaningful coverage of core LOB mechanics.

## Research Context

E-0001 compares Trilobite replay against an independent oracle. The scenario
matrix must be deterministic, small enough to review, and broad enough to cover
the mechanics that make a replay simulator canonical at the LOB level.

## Inputs

- E-0001 context and plan.
- Trilobite action/event semantics.
- Canonical LOB mechanics: FIFO within price, price priority, cancel/reduce,
  replace, and market-order sweep.

## Outputs

- Scenario definitions inside `0001_lob_oracle_validation.ipynb`.
- Per-scenario expected mechanics labels.
- Scenario count available to the structured result.

## Work Surface

- `experiments/E-0001-lob-oracle-validation/0001_lob_oracle_validation.ipynb`

## Scope

In:
- Synthetic deterministic L3-style event/action streams.
- Scenario definitions visible in notebook cells.
- Scenario labels and expected mechanic coverage.

Out:
- Reusable `src/` extraction.
- Cython parity.
- L2 queue assumption testing.
- Statistical analysis.

## Touchpoints

Create:
- `0001_lob_oracle_validation.ipynb`

Read:
- `CONTEXT.md`
- `plan/CONTEXT.md`

## Implementation Plan

1. Define a compact scenario operation vocabulary.
2. Create scenarios for FIFO, price priority, partial fill, cancel, reduce,
   replace, and market sweep.
3. Include expected snapshot prices for each scenario.
4. Assert that all required mechanics appear in the matrix.

## Acceptance Criteria

- [x] Notebook contains at least seven deterministic scenarios.
- [x] Scenarios cover FIFO, price priority, partial fill, cancel, reduce,
  replace, and market sweep.
- [x] Scenario operations can be run by both the oracle and Trilobite adapters.
- [x] Scenario definitions are visible in notebook cells.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert required mechanics are present.
- Assert scenario count is recorded in the structured result.

## Demo / Proof Artifact

- Scenario table/list in `0001_lob_oracle_validation.ipynb`.

## Dependencies

- E-0001 context and plan.

## Environment And Dependencies

- Python 3 with local `src/` import path.
- No external packages required.

## Risks And Blockers

- Scenario matrix could omit a key LOB mechanic.
- Scenario semantics could accidentally rely on Trilobite behavior instead of
  independent LOB logic.

## Working Notes

- Expanded from approved E-0001 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Created scenario matrix in terminal notebook and validated required mechanic coverage.
