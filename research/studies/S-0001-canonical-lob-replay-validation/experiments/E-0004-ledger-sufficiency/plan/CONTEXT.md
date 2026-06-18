---
id: S-0001/E-0004/PLAN
type: experiment_plan
tag: ledger-sufficiency
title: Ledger sufficiency validation plan
description: Plan for reconstructing downstream audit and accounting outputs from persisted replay ledgers.
study_id: S-0001
experiment_id: E-0004
status: expanded
---

# Plan

## Scientific Claim

The three-ledger replay record is sufficient to reconstruct downstream audit and
accounting outputs without hidden runner state.

## Data Requirements

No external data is required. The experiment uses synthetic replay market events
and a deterministic strategy. The persisted data surface is:

- caller-owned `market_events`;
- simulator-emitted `strategy_actions`;
- simulator-emitted `exchange_responses`.

## Methods

1. Run a deterministic replay with known market events and a simple strategy.
2. Serialize market events, strategy actions, and exchange responses as plain
   row dictionaries.
3. Discard the live engine/book object for all downstream analysis.
4. Reconstruct typed rows from the persisted dictionaries.
5. Derive audit ordering and causal links.
6. Use analyzers to derive inventory, fills, lifecycle, and equity.
7. Compare derived values and links to expected values.
8. Write a summary artifact and structured result.

## Environment And Dependencies

Python 3 with local `src/` import path. No external scientific packages are
required.

## Test Design

The notebook must verify:

- action trigger resolves to a market event row;
- ack response resolves to the emitted action row;
- fill response resolves to an order ID;
- fill metrics are derived from response rows;
- inventory and cash are derived from response rows;
- order lifecycle is derived from action and response rows;
- equity is derived from action/response rows plus caller-owned market events;
- audit timeline can be sorted without hidden runner state.

## Metrics

- `check_count`
- `passed_count`
- `failed_count`
- `market_event_count`
- `strategy_action_count`
- `exchange_response_count`
- `audit_row_count`

## Significance Or Validity Criteria

E-0004 supports P-0004 only if every listed sufficiency check passes.

## Support Criteria

- `failed_count == 0`
- every derived value matches expectation
- every required link resolves from persisted rows
- result record states no hidden engine/book state was used after serialization

## Dismissal Criteria

- any derived output requires live engine/book state;
- action/ack/fill links cannot be reconstructed;
- analyzer results differ from expected values;
- market mark/equity cannot be computed from caller-owned market events.

## Reproducibility Evidence

- Terminal notebook contains replay setup, row serialization, row
  reconstruction, analyzer calls, checks, and structured result construction.
- Summary JSON artifact is written by the notebook.
- Result Markdown links notebook and artifact.

## Notebook-First Implementation Rule

The experiment notebook is the primary evidence surface. Do not hide ledger
reconstruction in an external script or experiment-local `src/`.

## Robustness And Failure Checks

- Use plain dictionaries for persisted rows before reconstruction.
- Do not use the live engine/book after serialization except for the initial
  expected replay setup.
- Preserve failed checks in the summary artifact if any mismatch occurs.
- State the scope boundary: sufficiency for current analyzers and deterministic
  examples, not proof that every future analyzer is covered.

## Expected Outputs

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
- Final study demo contribution:
  - ledger sufficiency check table and summary status.
