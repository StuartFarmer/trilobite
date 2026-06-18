---
id: S-0001/E-0003
type: experiment
tag: l2-queue-assumptions
title: L2 queue assumption validation
description: Validate that Trilobite's synthetic L2 queue model is deterministic and explainable under declared queue-placement and cancel assumptions.
study_id: S-0001
local_id: E-0003
status: expanded
---

# E-0003 - L2 Queue Assumption Validation

## Posit

P-0003 - L2 Queue Model Is Internally Consistent.

## Claim

Given explicit queue-placement and cancel assumptions, L2 replay produces
deterministic, explainable fills consistent with the modeled queue.

## What We Are Testing

This experiment tests whether the synthetic queue model behaves exactly as its
declared assumptions imply. It focuses on:

- `placement_ahead_fraction`: how much visible market quantity is assumed to be
  ahead of our newly inserted order.
- `optimistic_cancel_probability`: how much public L2 quantity reduction is
  assumed to happen ahead of us versus behind us.
- explainability of fills from visible queue state transitions.

## Why It Matters

Aggregate L2 data does not contain true order IDs or true queue position. The
replay simulator can still be useful if its modeled queue assumptions are
explicit, deterministic, and auditable. This experiment tests that internal
consistency boundary.

## What This Will Tell Us

At the end of E-0003, we will know whether fills produced from aggregate depth
updates can be explained by the configured synthetic queue assumptions. This
does not prove that those assumptions match a real exchange's hidden L3 queue.

## Minimum Evidence

- A terminal notebook with queue-state traces for multiple values of
  `placement_ahead_fraction` and `optimistic_cancel_probability`.
- Per-scenario expected snapshots and fills derived from the stated assumptions.
- Exact comparisons between expected and actual trace rows.
- A structured result record with caveats and the next gate.

## Would Weaken Or Falsify If

- A fill cannot be explained from prior queue state and configured assumptions.
- A public book reduction removes quantity from an unexpected part of the queue.
- Changing a queue assumption does not produce deterministic trace differences.
- Expected and actual snapshots or fills diverge.

## Dependencies

- E-0001 result: supported.
- E-0002 result: supported.
- `MarketReplayBook` and `PriceLevelQueue` behavior.

## Stop / Continue / Branch Gates

- Continue to E-0004 only if every queue trace is deterministic and exactly
  matches expectation under its configured assumptions.
- Stop and repair if any trace contradicts the documented queue model.
- Branch into model-design work if the assumptions are deterministic but too
  weak or misleading for canonical replay language.

## Expected Deliverables

- Evidence notebook sequence:
  - `0001_l2_queue_assumptions.ipynb`
- Terminal notebook rule: highest-numbered notebook unless the result says
  otherwise.
- Structured result:
  - `results/R-0001.md`
- Optional experiment artifacts:
  - `artifacts/l2_queue_assumption_summary.json`
- Study-level critique:
  - pending.
- Study-level conclusion:
  - pending.
- Study-level next posits:
  - continue to E-0004 if supported.
- Study-level graph record:
  - pending conclusion layer.
