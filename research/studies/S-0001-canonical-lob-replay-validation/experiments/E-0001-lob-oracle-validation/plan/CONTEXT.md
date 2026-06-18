---
id: S-0001/E-0001/PLAN
type: experiment_plan
tag: lob-oracle-validation
title: Independent LOB oracle validation plan
description: Plan for comparing Trilobite replay against an independent L3-style oracle.
study_id: S-0001
experiment_id: E-0001
status: expanded
---

# Plan

## Scientific Claim

Trilobite's Python replay book matches an independent L3-style LOB oracle on
deterministic scenarios that cover core order-book mechanics.

## Data Requirements

No external data is required. The experiment uses synthetic deterministic
event/action streams with known queue truth.

Inputs:

- Scenario definitions in the evidence notebook.
- Trilobite event/action dataclasses.
- Trilobite `MarketReplayBook` with queue configuration chosen to avoid L2
  ambiguity where exact L3 matching is being tested.

## Methods

1. Implement a notebook-local independent oracle with explicit price levels and
   FIFO order queues.
2. Define deterministic scenario cases for the core LOB mechanics.
3. Execute each scenario through the oracle and through Trilobite.
4. Normalize fills and snapshots into comparable dictionaries/lists.
5. Compare exact equality for every scenario.
6. Save a structured summary artifact and result record.

## Environment And Dependencies

The notebook should run from the repo root with the project source path
available. No external scientific packages are required for E-0001 because the
proof is deterministic equality over synthetic event/action streams.

Validation command:

```bash
python3 - <<'PY'
import json
from pathlib import Path
nb = json.loads(Path("research/studies/S-0001-canonical-lob-replay-validation/experiments/E-0001-lob-oracle-validation/0001_lob_oracle_validation.ipynb").read_text())
ns = {}
for i, cell in enumerate(nb["cells"]):
    if cell.get("cell_type") == "code":
        src = "".join(cell.get("source", []))
        if src.strip():
            exec(compile(src, f"cell-{i}", "exec"), ns)
print(ns["result"]["status"])
PY
```

## Test Design

The scenario matrix must include at least:

- FIFO same-price fill order.
- Best-price priority across levels.
- Partial fill leaves remaining quantity.
- Cancel removes our resting order before a later trade.
- Reduce preserves priority and lowers remaining quantity.
- Replace to a new price cancels the old position and inserts at the new price.
- Market order consumes visible levels at best prices.

## Metrics

- `scenario_count`
- `passed_count`
- `failed_count`
- per-scenario `fills_match`
- per-scenario `snapshots_match`

## Significance Or Validity Criteria

E-0001 supports P-0001 only if every scenario has exact fill equality and exact
final snapshot equality. There is no statistical threshold because the evidence
is deterministic.

## Support Criteria

- `failed_count == 0`
- every scenario has `fills_match == True`
- every scenario has `snapshots_match == True`
- result record status is `supported`

## Dismissal Criteria

- any fill mismatch
- any snapshot mismatch
- inability to represent canonical oracle semantics independently
- need to modify oracle behavior solely to match Trilobite

## Reproducibility Evidence

- The terminal notebook contains the scenario definitions, oracle code,
  Trilobite execution code, comparison logic, and structured result
  construction.
- The summary JSON artifact is written by the notebook.
- The result Markdown links the notebook and artifact.

## Notebook-First Implementation Rule

The experiment notebook is the primary evidence surface. The oracle, scenario
matrix, comparisons, summary artifact, and structured result object must be
developed visibly in notebook cells. Do not hide the core analysis in a script,
`runpy`, shell command, or experiment-local `src/`.

## Robustness And Failure Checks

- Scenario definitions should include both passive maker fills and active market
  order fills.
- Scenario snapshots should include affected prices on both sides when relevant.
- The notebook should assert that all comparisons pass before constructing a
  supported result.
- If a scenario fails, the notebook should preserve expected and actual outputs
  in the comparison table for review.

## Expected Outputs

- Evidence notebook sequence:
  - `0001_lob_oracle_validation.ipynb`
- Terminal notebook rule: highest-numbered notebook unless the result says
  otherwise.
- Structured result:
  - `results/R-0001.md`
- Optional experiment artifacts:
  - `artifacts/lob_oracle_validation_summary.json`
- Study-level critique:
  - pending.
- Study-level conclusion:
  - pending.
- Study-level next posits:
  - continue to E-0002 if supported.
- Study-level graph record:
  - pending conclusion layer.
- Final study demo contribution:
  - oracle validation table and summary status.
