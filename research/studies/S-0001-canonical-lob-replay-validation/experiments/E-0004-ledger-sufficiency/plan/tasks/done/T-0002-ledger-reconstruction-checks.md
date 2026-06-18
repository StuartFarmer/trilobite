---
id: S-0001/E-0004/T-0002
type: ticket
tag: ledger-reconstruction-checks
title: Execute ledger reconstruction checks
description: Reconstruct audit ordering and analyzer outputs from persisted rows only.
study_id: S-0001
experiment_id: E-0004
local_id: T-0002
status: done
---

# T-0002 - Execute Ledger Reconstruction Checks

## Scientific Role

This ticket produces the primary E-0004 evidence: downstream audit and analyzer
outputs can be reconstructed from persisted ledgers.

## Research Context

The simulator output contract is intentionally lean. This ticket tests whether
that lean contract is sufficient for the current HFT analyzer needs.

## Inputs

- Plain row ledgers from T-0001.
- Analyzer package.

## Outputs

- Check rows for trigger, ack, fill, lifecycle, inventory, fill metrics, equity,
  and audit timeline.
- Summary JSON artifact.

## Work Surface

- `0001_ledger_sufficiency.ipynb`
- `artifacts/ledger_sufficiency_summary.json`

## Scope

In:
- row reconstruction;
- analyzer checks;
- ordering/link checks;
- summary artifact.

Out:
- new analyzer feature work;
- strategy performance analysis;
- study-level claim promotion.

## Touchpoints

Modify:
- `0001_ledger_sufficiency.ipynb`

Create:
- `artifacts/ledger_sufficiency_summary.json`

## Implementation Plan

1. Reconstruct typed dataclasses from plain row dictionaries.
2. Build audit timeline rows.
3. Resolve action trigger, ack action ID, and fill order ID links.
4. Run analyzers from reconstructed rows.
5. Compare derived outputs to expected values.
6. Write summary artifact.

## Acceptance Criteria

- [x] Trigger links resolve from rows.
- [x] Ack links resolve from rows.
- [x] Fill/order links resolve from rows.
- [x] Inventory, cash, fill metrics, lifecycle, and equity checks pass.
- [x] Audit timeline can be sorted from row fields.
- [x] Summary artifact is written.

## Validation / Test Plan

- Execute notebook cells through Python.
- Assert `failed_count == 0`.
- Assert artifact exists and reports supported status.

## Demo / Proof Artifact

- Terminal notebook check table.
- `artifacts/ledger_sufficiency_summary.json`

## Dependencies

- T-0001 persisted ledgers.

## Environment And Dependencies

- Python 3 with local `src/` import path.

## Risks And Blockers

- If a check requires hidden state, the output contract must be repaired or the
  claim narrowed.

## Working Notes

- Expanded from approved E-0004 plan.
- 2026-06-17: Started execution.
- 2026-06-17: Executed terminal notebook successfully; 16/16 persisted-row sufficiency checks passed.
