---
id: S-0001/E-0001
type: experiment
tag: lob-oracle-validation
title: Independent LOB oracle validation
description: Compare Trilobite replay against an independent notebook-local LOB oracle on deterministic L3-style event streams.
study_id: S-0001
local_id: E-0001
status: expanded
---

# E-0001 - Independent LOB Oracle Validation

## Posit

P-0001 - Core LOB Mechanics.

## Claim

The simulator obeys canonical LOB mechanics for deterministic L3-style event
streams.

## What We Are Testing

This experiment tests whether Trilobite's Python replay book produces the same
fills and final book snapshots as an independent, notebook-local LOB oracle for
exact deterministic scenarios where queue truth is known.

The comparison covers:

- FIFO priority within one price level.
- Price priority across multiple levels.
- Partial and full resting-order fills.
- Cancel behavior.
- Reduce behavior.
- Replace behavior as cancel/reinsert semantics when price or side changes.
- Market-order sweeping through visible depth.

## Why It Matters

Canonical replay claims depend first on basic LOB mechanics. If Trilobite fails
an exact known-queue oracle case, then backend parity, L2 queue assumptions, and
ledger analyzers cannot rescue the canonicality claim.

## What This Will Tell Us

At the end of E-0001, we will know whether the Python replay book matches an
independent L3-style oracle on a defined scenario matrix. This supports only
the scoped L3 mechanics posit. It does not prove exact historical fills from
aggregate L2 data.

## Minimum Evidence

- A terminal evidence notebook with visible oracle implementation, scenario
  definitions, Trilobite execution, comparison tables, and summary metrics.
- Scenario-level pass/fail rows for fills and final snapshots.
- A structured result record linking to the terminal notebook.
- Any divergence must include the scenario name, expected output, actual output,
  and affected mechanic.

## Would Weaken Or Falsify If

- Any scenario emits different fill side, price, quantity, order ID, maker flag,
  or timestamp.
- Any final snapshot differs after executing equivalent events/actions.
- The oracle must be changed to match Trilobite behavior without a documented
  independent rationale.
- The experiment cannot define enough scenarios to cover the core mechanics.

## Dependencies

- Current Trilobite Python replay implementation.
- Typed event and action dataclasses in `trilobite_sim.events`.
- No external market data is required for E-0001.

## Stop / Continue / Branch Gates

- Continue to E-0002 only if all E-0001 oracle cases pass exactly.
- Stop and repair Trilobite if a divergence is found and the oracle semantics
  match canonical LOB behavior.
- Branch the workflow if a divergence exposes an intentional modeled assumption
  that must be documented before backend parity testing.

## Expected Deliverables

- Evidence notebook sequence:
  - `0001_lob_oracle_validation.ipynb`
- Terminal notebook rule: highest-numbered notebook unless the result says
  otherwise.
- Structured result:
  - `results/R-0001.md`
- Optional experiment artifacts:
  - `artifacts/lob_oracle_validation_summary.json`
- Study-level critique:
  - pending after E-0001 result.
- Study-level conclusion:
  - pending after critique.
- Study-level next posits:
  - continue to E-0002 if E-0001 is supported.
- Study-level graph record:
  - pending conclusion layer.
