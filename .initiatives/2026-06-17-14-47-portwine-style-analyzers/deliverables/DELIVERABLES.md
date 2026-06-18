# Deliverables

## D1: Analyzer Package Skeleton
**Outcome**:
Create a Portwine-style analyzer package with base class and explicit exports.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_analyzers.py -q`
**Acceptance Checks**:
- [x] `Analyzer` exposes `analyze(actions, responses, *args, **kwargs)`.
- [x] `Analyzer` exposes optional `plot(actions, responses, *args, **kwargs)`.
- [x] `trilobite_sim.analyzers` exports the base class and concrete MVP analyzers.
**Dependencies**:
None.
**Notes**:
Use explicit exports for the first pass instead of Portwine's eager auto-scan.

## D2: Inventory And Fill Metrics Analyzers
**Outcome**:
Derive position, cash ticks, buy/sell quantity, maker counts, fill counts, and fill totals from response rows.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_analyzers.py tests/test_notebook_market_making_integration.py -q`
**Acceptance Checks**:
- [x] Inventory analyzer derives final position and cash ticks from fill responses.
- [x] Fill metrics analyzer derives fill count, total filled quantity, maker ratio inputs, buy qty, and sell qty.
- [x] Analyzers ignore non-fill responses where appropriate.
**Dependencies**:
D1.
**Notes**:
These analyzers require only `actions` and `responses`.

## D3: Order Lifecycle Analyzer
**Outcome**:
Derive a conservative order lifecycle report from strategy actions plus exchange responses.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_analyzers.py tests/test_replay_loop.py -q`
**Acceptance Checks**:
- [x] Acked orders link through `ack.payload.action_id` and `ack.payload.order_id`.
- [x] Fill quantities aggregate by `order_id`.
- [x] Output includes first action timestamp, ack timestamp, filled qty, and simple status.
**Dependencies**:
D1, D2.
**Notes**:
MVP should report observed lifecycle facts without over-modeling cancel/reduce/replace.

## D4: Equity Analyzer With Market Context
**Outcome**:
Derive cash, position, inventory value, and equity curve using caller-owned market events for marks.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_analyzers.py -q`
**Acceptance Checks**:
- [x] Market events are supplied to analyzer config, not simulator output.
- [x] Analyzer supports a simple mid mark from best bid/best ask.
- [x] Analyzer returns plain dictionary/list results.
**Dependencies**:
D1, D2.
**Notes**:
Keep mark reconstruction minimal and deterministic.

## D5: Documentation And Notebook Integration
**Outcome**:
Show analyzer usage in README and the lean output demo notebook.
**Demo**:
Execute `notebooks/08_lean_simulation_outputs.ipynb` cells or run the notebook integration test if added.
**Acceptance Checks**:
- [x] Notebook uses analyzers instead of local inventory/fill derivation where practical.
- [x] README documents the analyzer call style.
- [x] Docs state analyzers derive reports from action/response rows and do not modify run output.
**Dependencies**:
D1, D2, D3, D4.
**Notes**:
Keep notebook simple and focused on the new analyzer system.

## D6: Final Validation
**Outcome**:
Full project validation passes with the analyzer system.
**Demo**:
`COVERAGE_JSON=/tmp/trilobite_coverage_final.json scripts/test_full_coverage.sh`
**Acceptance Checks**:
- [x] Full test suite passes.
- [x] Required coverage threshold is preserved.
- [x] Generated artifacts are not committed.
**Dependencies**:
D1, D2, D3, D4, D5.
**Notes**:
Use the existing full coverage gate.
