# Initiative: Lean Simulation Output Contract

## Stack
- Language: Python 3.14 with optional Cython extensions
- Package manager: uv-backed commands in project scripts
- Test runner: pytest
- Build: Cython extension build through `setup.py build_ext --inplace` via `scripts/test_full_coverage.sh`
- UI: None
- CI: No repository workflow discovered in this workspace

## Goal
Replace replay-run outputs with the lean MVP output contract: per-run `strategy_actions` and `exchange_responses` only. Keep the immutable market event input stream outside the runner return value and defer accounting, summaries, PnL, lifecycle reports, and HFT analyzers to later work.

## Problem Statement
The current replay API returns `ReplayResult(actions, fills)`, where actions are typed strategy objects and fills are typed fill objects. The latest repo-data notebook helper additionally wraps run outputs with input events, engine state, strategy state, final accounting, and summary counts. That is useful for a demonstration but too heavy for the simulator boundary. The simulator should emit only the facts it produces during a run, using generic row shapes that can be stored many times against a single static market input source.

## Success Definition
The replay boundary returns only:

```text
strategy_actions
- action_id
- ts_ns
- trigger
- type
- payload

exchange_responses
- response_id
- ts_ns
- type
- payload
```

The original `market_events` stream remains caller-owned input data and is not returned by the runner. Existing action/fill behavior remains deterministic, and Python/Cython parity tests continue to pass through the new output contract.

## Non-Goals
- Design or implement analyzers.
- Add PnL, accounting, lifecycle, or risk summary outputs to the runner.
- Add run metadata, run ids, strategy ids, hashes, or storage partitioning.
- Add latency simulation beyond preserving the schema shape where response timestamps can differ from action timestamps.
- Rework market data adapters or input event schemas.

## Constraints
- The output schemas must stay generic and minimal.
- Known current action types are limited to `new_limit`, `market_order`, `cancel`, `reduce`, and `replace`.
- Exchange responses should only carry linkage in `payload` when needed, such as `ack.payload.action_id` and fill `payload.order_id`.
- Cython surfaces already use primitive action/fill batches and should be adapted without adding extra per-row metadata.
- Tests currently require 100% coverage through `scripts/test_full_coverage.sh`.

## Assumptions
- `trigger` means the zero-based input event id that caused the strategy callback.
- `strategy_actions.ts_ns` is the strategy decision timestamp.
- `exchange_responses.ts_ns` is the simulated exchange response timestamp.
- Fill responses can be linked to prior actions through `payload.order_id`; they do not need `action_id`.
- The old `ReplayResult` can either be replaced or retained only as a temporary internal compatibility detail, but it should not remain the public runner output.

## Risk Posture
Medium. The change is conceptually small but touches the core replay API, examples, notebook integration, Python tests, and Cython parity expectations. The main risk is accidental broadening into analyzer design; this initiative should stay focused on output row shape and deterministic emission.

## Next Step
Run planning for this initiative.
