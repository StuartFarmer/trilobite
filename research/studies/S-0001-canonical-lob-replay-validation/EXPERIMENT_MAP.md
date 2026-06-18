---
id: S-0001/EXPERIMENT_MAP
type: experiment_map
title: Canonical LOB replay validation experiment map
description: Approved mutable workflow map for validating Trilobite as a canonical LOB replay simulator.
study_id: S-0001
status: approved
---

# Experiment Map

## P-0001 - Core LOB Mechanics

Claim:
The simulator obeys canonical LOB mechanics for deterministic L3-style event
streams.

Why it matters:
If the replay book cannot match an independent oracle on exact known queue
states, no downstream canonical replay claim is valid.

Minimum test:
Generated or fixture-based L3 cases covering add, cancel, reduce, replace,
market order sweep, partial fills, full fills, price priority, and FIFO
priority.

Would weaken or falsify if:
Any fill price, side, order ID, quantity, or final book state diverges from the
oracle.

Experiment:
E-0001 - Independent LOB Oracle Validation.

## P-0002 - Backend Equivalence

Claim:
Python and Cython replay backends produce identical fills and final book states
for the same event/action streams.

Minimum test:
Run the scenario matrix through Python, Cython queue backend, and typed Cython
replay.

Would weaken or falsify if:
Backends diverge in fills, ordering, snapshots, or lifecycle edge cases.

Experiment:
E-0002 - Python/Cython Backend Parity.

## P-0003 - L2 Queue Model Is Internally Consistent

Claim:
Given explicit queue-placement and cancel assumptions, L2 replay produces
deterministic, explainable fills consistent with the modeled queue.

Minimum test:
Notebook showing queue evolution under different `placement_ahead_fraction` and
`optimistic_cancel_probability` values.

Would weaken or falsify if:
Fills cannot be explained by queue state transitions or public depth changes.

Experiment:
E-0003 - L2 Queue Assumption Validation.

## P-0004 - Replay Output Is Audit-Sufficient

Claim:
`market_events`, `strategy_actions`, and `exchange_responses` are sufficient to
reconstruct order lifecycle, fills, inventory, cash, and equity without hidden
runner state.

Minimum test:
Analyzer reconstruction exactly matches runner-visible fills and snapshots
across scenarios.

Would weaken or falsify if:
Derived lifecycle or PnL requires hidden mutable state not present in the three
ledgers.

Experiment:
E-0004 - Ledger Sufficiency Validation.

## P-0005 - Canonical Replay Scope Is Correctly Bounded

Claim:
The simulator can be promoted as a canonical replay simulator only within
documented assumptions, not as proof of exact exchange fills from L2 alone.

Minimum test:
Structured critique and conclusion separate exact L3 proof, modeled L2 proof,
and unsupported real-exchange claims.

Would weaken or falsify if:
The study evidence requires unverifiable assumptions or overclaims L2 fill
exactness.

Experiment:
E-0005 - Scope Critique And Canonicality Conclusion.

## Workflow Gates

- Continue from E-0001 to E-0002 only if independent oracle cases match exactly.
- Stop or repair if any fill ordering, price, side, order ID, or quantity
  diverges from the oracle.
- Continue from E-0002 to E-0003 only if Python/Cython parity is exact.
- Promote a canonical replay claim only after critique confirms the claim is
  scoped to declared assumptions.

## Active Experiment

E-0001 / P-0001 is the only instantiated experiment at study creation.
