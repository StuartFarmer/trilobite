---
id: S-0001/E-0003/PLAN
type: experiment_plan
tag: l2-queue-assumptions
title: L2 queue assumption validation plan
description: Plan for tracing and validating synthetic queue behavior under L2 replay assumptions.
study_id: S-0001
experiment_id: E-0003
status: expanded
---

# Plan

## Scientific Claim

Trilobite's L2 synthetic queue model produces fills and snapshots that are
fully explainable from configured queue-placement and cancel assumptions.

## Data Requirements

No external data is required. The experiment uses synthetic depth updates,
strategy limit orders, and public trades with known expected model behavior.

## Methods

1. Define deterministic queue-assumption scenarios.
2. For each scenario, run `MarketReplayBook` step by step.
3. Record snapshots before and after each step.
4. Record fills emitted at each step.
5. Compare final snapshots and fills to expectation derived from the stated
   assumption.
6. Write a summary artifact and structured result.

## Environment And Dependencies

Python 3 with local `src/` import path. No external scientific packages are
required; the proof is deterministic equality over integer queue states.

## Test Design

The notebook must include:

- placement sweep with `placement_ahead_fraction` values `0.0`, `0.5`, and
  `1.0`.
- cancel-model sweep with `optimistic_cancel_probability` values `0.0`, `0.5`,
  and `1.0`.
- a combined scenario showing a public book reduction followed by a trade.
- trace rows that expose queue state before and after each step.

## Metrics

- `scenario_count`
- `trace_row_count`
- `passed_count`
- `failed_count`
- per-scenario `fills_match`
- per-scenario `snapshots_match`

## Significance Or Validity Criteria

E-0003 supports P-0003 only if every scenario's fills and final snapshots match
the expectation derived from the configured queue assumptions.

## Support Criteria

- `failed_count == 0`
- every scenario has expected fill equality
- every scenario has expected snapshot equality
- trace rows visibly show how fills arise from queue state

## Dismissal Criteria

- any unexplained fill
- any snapshot mismatch
- any nondeterministic trace
- hidden state required to explain a fill

## Reproducibility Evidence

- Terminal notebook contains scenario definitions, trace execution, comparison
  logic, and structured result construction.
- Summary JSON artifact is written by the notebook.
- Result Markdown links notebook and artifact.

## Notebook-First Implementation Rule

The experiment notebook is the primary evidence surface. The queue tracing and
expectation construction must be visible in notebook cells and not hidden in an
external script or experiment-local `src/`.

## Robustness And Failure Checks

- Compare both final fills and final snapshots.
- Preserve mismatch rows in the summary artifact if any failure occurs.
- Include assumption caveats in the result.
- Do not infer real exchange queue truth from the deterministic model trace.

## Expected Outputs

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
- Final study demo contribution:
  - queue-assumption trace table and summary status.
