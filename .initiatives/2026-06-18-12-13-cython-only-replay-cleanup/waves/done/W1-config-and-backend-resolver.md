# W1: Config And Backend Resolver

**Status**: DONE
**Entry**:
Initiative analysis identifies Python book imports in product resolver code.
**Exit**:
Product resolver and config imports no longer require the Python book
implementation, and missing Cython behavior is explicit.
**Parallelization**:
Sequential (1 owner): S1.1 must land before resolver cleanup in S1.2; S1.3
then removes Python state-view coupling.
**Deliverables**:
D1, D2

## Tickets
- S1.1-neutral-queue-config.md
- S1.2-cython-only-resolver.md
- S1.3-engine-state-view-only.md

## Exit Criteria
- [x] `QueueConfig` imports are neutralized.
- [x] `create_replay_engine()` no longer constructs `PythonReplayEngine`.
- [x] `state_view.py` has no `MarketReplayBook` import.

## Working Notes
- 2026-06-18: Completed W1 and validated with
  `UV_CACHE_DIR=.uv-cache uv run --python 3.14 --with pytest python -m pytest tests/test_engine_backend_contract.py tests/test_strategy_loop.py tests/test_state_view.py tests/test_lifecycle_replay_fixtures.py -q`.
