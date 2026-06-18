---
id: S-0001/E-0004
type: experiment
tag: ledger-sufficiency
title: Ledger sufficiency validation
description: Validate that market events, strategy actions, and exchange responses are sufficient to reconstruct downstream audit and accounting outputs.
study_id: S-0001
local_id: E-0004
status: expanded
---

# E-0004 - Ledger Sufficiency Validation

## Posit

P-0004 - Replay Output Is Audit-Sufficient.

## Claim

`market_events`, `strategy_actions`, and `exchange_responses` are sufficient to
reconstruct order lifecycle, fills, inventory, cash, and equity without hidden
runner state.

## What We Are Testing

This experiment tests whether a replay run can be audited after the live engine
and book are discarded. The notebook persists the caller-owned market events and
the two simulator output tables as plain rows, reconstructs typed rows from
those persisted ledgers, and derives:

- linear input/action/response ordering;
- action trigger links;
- exchange ack links;
- fill/order lifecycle links;
- inventory and cash;
- fill metrics;
- order lifecycle;
- mark-based equity.

## Why It Matters

The simulator is intentionally lean. It should not return summaries, accounting,
or lifecycle objects as first-class run output. Those should be derived later
from the ledgers. This experiment tests that design directly.

## What This Will Tell Us

At the end of E-0004, we will know whether the current output contract is
sufficient for downstream HFT audit/analyzer workflows in deterministic replay
examples.

## Minimum Evidence

- A terminal notebook that serializes `market_events`, `strategy_actions`, and
  `exchange_responses` as plain rows.
- Reconstruction and analyzer derivation from those rows only.
- Exact expected values for lifecycle, fills, inventory, cash, equity, and audit
  links.
- A structured summary artifact and result record.

## Would Weaken Or Falsify If

- Any derived metric requires access to the live engine/book.
- Action trigger links cannot be resolved from market event IDs.
- Ack responses cannot be linked to actions.
- Fill responses cannot be linked to orders.
- Inventory, cash, lifecycle, or equity cannot be reconstructed from persisted
  rows plus caller-owned market events.

## Dependencies

- E-0001 result: supported.
- E-0002 result: supported.
- E-0003 result: supported.
- Analyzer package: inventory, fills, lifecycle, equity.

## Stop / Continue / Branch Gates

- Continue to E-0005 only if all E-0004 ledger sufficiency checks pass.
- Stop and repair the output contract if a required audit output needs hidden
  runner state.
- Branch into analyzer design if ledgers are sufficient but analyzer APIs are
  too weak for review.

## Expected Deliverables

- Evidence notebook sequence:
  - `0001_ledger_sufficiency.ipynb`
- Terminal notebook rule: highest-numbered notebook unless the result says
  otherwise.
- Structured result:
  - `results/R-0001.md`
- Optional experiment artifacts:
  - `artifacts/ledger_sufficiency_summary.json`
- Study-level critique:
  - pending.
- Study-level conclusion:
  - pending.
- Study-level next posits:
  - continue to E-0005 if supported.
- Study-level graph record:
  - pending conclusion layer.
