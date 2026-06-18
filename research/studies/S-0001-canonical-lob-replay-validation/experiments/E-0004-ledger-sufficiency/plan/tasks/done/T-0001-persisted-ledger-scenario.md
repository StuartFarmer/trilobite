---
id: S-0001/E-0004/T-0001
type: ticket
tag: persisted-ledger-scenario
title: Create persisted ledger replay scenario
description: Build a deterministic replay scenario and serialize market events, strategy actions, and exchange responses as plain rows.
study_id: S-0001
experiment_id: E-0004
local_id: T-0001
status: done
---

# T-0001 - Create Persisted Ledger Replay Scenario

## Scientific Role

This ticket creates the exact persisted ledger inputs for the sufficiency test.

## Research Context

E-0004 must test persisted rows, not live engine/book state. The notebook first
runs replay, then serializes the three ledgers as plain dictionaries.

## Inputs

- E-0004 context and plan.
- `run_strategy_loop`.
- Typed event/action/output rows.

## Outputs

- `0001_ledger_sufficiency.ipynb` with market/action/response row tables.

## Work Surface

- `0001_ledger_sufficiency.ipynb`

## Scope

In:
- deterministic replay scenario;
- row serialization;
- count checks.

Out:
- analyzer validation;
- result record.

## Touchpoints

Create:
- `0001_ledger_sufficiency.ipynb`

## Implementation Plan

1. Define market events.
2. Define deterministic strategy.
3. Run replay.
4. Serialize `market_events`, `strategy_actions`, and `exchange_responses`.
5. Assert expected row counts and basic row shapes.

## Acceptance Criteria

- [x] Market events are serialized as plain rows.
- [x] Strategy actions are serialized as plain rows.
- [x] Exchange responses are serialized as plain rows.
- [x] The notebook states that downstream checks use persisted rows.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert row counts and key shapes.

## Demo / Proof Artifact

- Ledger row tables in terminal notebook.

## Dependencies

- E-0003 result supported.

## Environment And Dependencies

- Python 3 with local `src/` import path.

## Risks And Blockers

- Accidentally using the live engine/book for downstream analysis would weaken
  the sufficiency proof.

## Working Notes

- Expanded from approved E-0004 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Created terminal notebook persisted-row setup and validated ledger counts/shapes.
