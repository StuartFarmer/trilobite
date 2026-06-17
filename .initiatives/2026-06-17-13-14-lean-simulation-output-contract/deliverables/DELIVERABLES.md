# Deliverables

## D1: Lean Output Primitives
**Outcome**:
Minimal Python dataclasses represent per-run strategy action rows, exchange response rows, and the simulation output container.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_outputs.py -q`
**Acceptance Checks**:
- [x] Strategy action rows contain only `action_id`, `ts_ns`, `trigger`, `type`, and `payload`.
- [x] Exchange response rows contain only `response_id`, `ts_ns`, `type`, and `payload`.
- [x] Simulation output contains only action and response row tuples.
**Dependencies**:
None.
**Notes**:
No analyzer, run metadata, or copied market event fields belong in these primitives.

## D2: Action And Response Serializers
**Outcome**:
Current typed order actions and fills can be serialized into the lean row contract.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_outputs.py tests/test_strategy_loop.py -q`
**Acceptance Checks**:
- [x] All five current order action classes serialize to stable type strings and payloads.
- [x] Accepted actions produce `ack` responses carrying `action_id` and `order_id` in payload.
- [x] Fills produce `fill` responses carrying only fill-specific payload fields.
**Dependencies**:
D1.
**Notes**:
Serializers are the only place that should know the typed action classes.

## D3: Python Replay Emits Lean Outputs
**Outcome**:
Python replay runners return the lean simulation output rather than typed `ReplayResult(actions, fills)`.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_replay_loop.py tests/test_strategy_loop.py tests/test_notebook_market_making_integration.py -q`
**Acceptance Checks**:
- [x] Runners do not return input events.
- [x] Runners do not return accounting or summary fields.
- [x] Multi-action ordering remains deterministic.
- [x] Fill behavior remains equivalent when reconstructed from exchange responses.
**Dependencies**:
D1, D2.
**Notes**:
The backend may still use typed action/fill objects internally.

## D4: Cython Output Parity Boundary
**Outcome**:
Cython primitive action/fill outputs are exposed or adapted to the same lean strategy action and exchange response rows used by Python.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_cython_replay_loop.py tests/test_cython_event_batch.py -q`
**Acceptance Checks**:
- [x] Existing Cython action kinds map to the same MVP action type strings.
- [x] Existing Cython fill rows map to `fill` exchange responses.
- [x] Python and Cython parity tests compare lean rows, not typed `ReplayResult` fields.
**Dependencies**:
D1, D2.
**Notes**:
Avoid changing compiled internals unless necessary for the output contract.

## D5: Examples And Notebook Use Output Rows Only
**Outcome**:
The repo market-making helper and notebook demonstrate the lean output rows and keep derived accounting/summary outside the runner return.
**Demo**:
`UV_CACHE_DIR=.uv-cache uv run pytest tests/test_notebook_market_making_integration.py -q`
**Acceptance Checks**:
- [x] Example run object does not carry input events as an output field.
- [x] Example run object does not carry simulator-produced accounting or summary fields.
- [x] Notebook assertions derive counts/fill totals from action and response rows.
**Dependencies**:
D3.
**Notes**:
This is not the analyzer design. Test-local derivations are acceptable only to validate migration.

## D6: Final Coverage And Contract Documentation
**Outcome**:
The output contract is documented and the full coverage gate passes.
**Demo**:
`COVERAGE_JSON=/tmp/trilobite_coverage_final.json scripts/test_full_coverage.sh`
**Acceptance Checks**:
- [x] README or docs describe the three-table model: static market events, per-run strategy actions, per-run exchange responses.
- [x] Full test suite passes with required coverage.
- [x] No generated lockfiles or coverage artifacts are committed.
**Dependencies**:
D1, D2, D3, D4, D5.
**Notes**:
Keep docs focused on output shape, not analyzers.
