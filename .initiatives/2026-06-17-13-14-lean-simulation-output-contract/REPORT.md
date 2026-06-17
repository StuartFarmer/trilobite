# Analysis Report: Lean Simulation Output Contract

## Executive Summary
- The replay boundary currently leaks implementation-specific typed outputs instead of emitting the lean generic action/response rows needed for repeatable HFT simulations.
- Example and notebook integration have already grown derived fields that should live outside the simulator output path.
- Cython primitive batches are close to the desired storage shape, but they still model `actions` and `fills` rather than generic `strategy_actions` and `exchange_responses`.
- The input market stream is already caller-owned and should remain outside the return object.

## Findings

### 1. Public replay output is still `actions + fills`, not generic simulator output rows
- Evidence: `src/trilobite_sim/replay.py` defines `ReplayResult` with `fills: list[FillEvent]` and `actions: list[OrderAction]`, then both `run_replay` and `run_strategy_loop` return that type.
- Impact: The runner exposes typed Python implementation objects instead of a stable per-run output contract. This makes persistence, repeated runs over one input source, and Python/Cython parity harder to reason about.
- Recommendation: Introduce lean output dataclasses for strategy action rows and exchange response rows, then have replay runners return only those rows.
- Risk: Existing tests and examples assert directly against typed actions/fills and will need systematic migration.

### 2. The current strategy loop has the exact hook point needed for action/response emission
- Evidence: `run_strategy_loop` applies each input event, calls `strategy.on_event(event, backend.view())`, appends each normalized action, and applies the order action through the backend.
- Impact: The lean output model can be added without changing strategy authoring. The runner already knows the triggering input event position and can assign `action_id` / `response_id` counters.
- Recommendation: Keep typed order actions internal to strategy/backend execution and serialize them only at the runner boundary.
- Risk: The runner must preserve action ordering for multi-action strategy returns and maintain the current behavior around market-event-generated fills.

### 3. Known action types are bounded and already centralized
- Evidence: `src/trilobite_sim/events.py` defines `LimitOrderAction`, `MarketOrderAction`, `CancelOrderAction`, `ReduceOrderAction`, and `ReplaceOrderAction`; `src/trilobite_sim/cython_events.py` mirrors these as `ACTION_LIMIT`, `ACTION_MARKET`, `ACTION_CANCEL`, `ACTION_REDUCE`, and `ACTION_REPLACE`.
- Impact: A simple serializer can map current action classes into generic action rows without inventing a broader action taxonomy.
- Recommendation: Use only these type strings for MVP: `new_limit`, `market_order`, `cancel`, `reduce`, and `replace`.
- Risk: If serializers are split across Python and Cython paths without shared tests, names or payload shapes can drift.

### 4. Exchange responses should start smaller than existing fill outputs
- Evidence: Current `FillEvent` carries `ts_ns`, `order_id`, `side`, `price`, `qty`, and `maker`. The backend methods return fills from market events and order actions; there is no ack/reject concept yet.
- Impact: Fills can become generic exchange responses directly, but acks need to be added so strategy actions have an exchange-side receipt record.
- Recommendation: Emit `ack` responses for accepted actions and `fill` responses for generated fills. Keep rejection support minimal and only where unsupported or invalid action paths are surfaced intentionally.
- Risk: Adding acks changes expected output counts; tests must assert order and payloads explicitly to avoid accidental ambiguity.

### 5. Notebook/example helper currently mixes simulator output with derived analysis
- Evidence: `examples/repo_market_making.py` defines `MarketMakingRun` with `events`, `strategy`, `engine`, `result`, `accounting`, and `summary`. `tests/test_notebook_market_making_integration.py` asserts final accounting and summary values.
- Impact: This pattern conflicts with the desired simulator boundary and encourages analysis fields to be carried through the run output.
- Recommendation: Convert the example to call the runner, inspect `strategy_actions` and `exchange_responses`, and use test-local derivations only for assertions until analyzers are designed later.
- Risk: Removing convenience fields may make the notebook less readable unless the output tables are shown plainly.

### 6. Cython output rows are already primitive but not semantically aligned
- Evidence: `CythonReplayResultBatch` currently contains `actions: CythonOrderActionBatch` and `fills: CythonFillBatch`. Tests compare those materialized rows against Python `ReplayResult.actions` and `ReplayResult.fills`.
- Impact: The Cython path can be aligned with the lean output contract through adapters and parity tests before deeper compiled runner changes.
- Recommendation: Keep Cython internals primitive, but expose or adapt them as generic strategy action and exchange response rows at the Python boundary.
- Risk: Full Cython response emission may be constrained by existing extension functions. The first pass should avoid expanding compiled scope unless required for parity.

## Quick Wins
- Add a small `outputs.py` module with minimal frozen dataclasses.
- Add action serializer tests for all five current action types.
- Add fill-to-response and ack response serializer tests.
- Update strategy loop tests to assert generic output rows for a small multi-action scenario.

## Medium Changes
- Change `run_strategy_loop` and `run_replay` return values from `ReplayResult` to the lean output type.
- Migrate existing tests that read `.actions` and `.fills` to use output rows.
- Update repo-data notebook integration to derive counts from response rows instead of bundled summary/accounting.
- Add Cython parity adapters and row-shape tests.

## High-Risk Decisions
- Whether to remove `ReplayResult` immediately or keep it as a private/internal helper during migration.
- Whether `run_replay` and `run_strategy_loop` should share one output builder or duplicate minimal logic.
- How much Cython extension surface to change in the same initiative versus adapting existing primitive batches at the Python layer.

## Guardrails
- Do not return input market events from runner outputs.
- Do not add `run_id`, `source`, `symbol`, `seq`, `reason`, `side`, `price`, `qty`, or other expanded columns to every output row.
- Do not design analyzers in this initiative.
- Do not add summary/accounting/PnL convenience fields to the runner return object.
- Keep all added output rows generic: ids, timestamp, type, payload, and `trigger` only for strategy actions.
