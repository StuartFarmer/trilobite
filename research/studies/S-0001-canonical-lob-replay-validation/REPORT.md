---
id: S-0001/REPORT
type: study_report
title: Canonical LOB Replay Validation Report
study_id: S-0001
status: complete_review_required
---

# Canonical LOB Replay Validation Report

## Executive Summary

This study supports a bounded canonical replay claim for Trilobite:

Trilobite can be treated as a canonical replay simulator for deterministic LOB
mechanics and modeled L2 queue replay under explicitly declared assumptions,
across the tested Python and Cython backends. Current analyzer outputs can be
reconstructed from caller-owned `market_events` plus simulator-emitted
`strategy_actions` and `exchange_responses`.

This study does not prove exact historical exchange-fill reconstruction from
aggregate L2 data alone. For L2 data, canonicality is relative to the configured
queue assumptions.

The claim is recorded as `C-0001` with status `proposed_review_required`; it has
not been accepted without human review.

## Evidence Summary

| Experiment | Question | Result |
|---|---|---|
| E-0001 | Does Python replay match an independent L3-style LOB oracle? | Supported: 7 / 7 scenarios passed |
| E-0002 | Do Cython backends match Python replay? | Supported: 14 / 14 comparisons passed |
| E-0003 | Are L2 queue assumptions deterministic and explainable? | Supported: 6 / 6 scenarios passed |
| E-0004 | Are lean output ledgers sufficient for tested analyzers? | Supported: 16 / 16 checks passed |
| E-0005 | What scoped canonicality claim is justified? | Supported: bounded claim proposed |

## What Is Proven

- Core deterministic LOB mechanics match an independent oracle on the tested
  scenario matrix.
- Python, Cython object, and Cython typed backends produce the same observable
  fills and final book states on the tested scenarios.
- The L2 synthetic queue model behaves deterministically under explicit
  `placement_ahead_fraction` and `optimistic_cancel_probability` assumptions.
- The lean output design is sufficient for current analyzer reconstruction:
  `market_events`, `strategy_actions`, and `exchange_responses`.

## What Is Not Proven

- Exact historical fill truth from aggregate L2 data alone.
- Empirical realism of queue-position assumptions without L3 or venue-native
  calibration data.
- Venue-specific matching rules not encoded in the scenario matrix.
- Future analyzer sufficiency if those analyzers require new fields.
- Latency, fee, multi-symbol, auction, hidden-liquidity, iceberg, or
  self-trade-prevention realism.

## Output Architecture Implication

The study reinforces the lean output architecture:

- `market_events` remain caller-owned input context.
- `strategy_actions` are simulator/strategy decisions emitted as rows.
- `exchange_responses` are simulator exchange outputs emitted as rows.

Derived outputs such as cash, inventory, PnL, equity, fill metrics, lifecycle
state, and audit timelines should remain analyzer products, not runner return
state.

## Claim Status

`claims/C-0001.md` is proposed with `status: proposed_review_required`.

Human review should either accept the scoped claim, narrow it further, or hold
it pending empirical queue-calibration work.

## Recommended Next Work

1. Add property-based replay fuzzing for broader invariant coverage.
2. Calibrate L2 queue assumptions against L3 or venue-native lifecycle data.
3. Extend parity and oracle scenarios for additional venue rules and order
   types.
4. Add reproducible benchmark gates for the Cython canonical backend.
5. Add latency-response modeling tests once effective-time behavior is expanded.
