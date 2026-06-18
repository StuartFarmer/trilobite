# W1: Config And Backend Resolver

**Status**: TODO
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
- [ ] `QueueConfig` imports are neutralized.
- [ ] `create_replay_engine()` no longer constructs `PythonReplayEngine`.
- [ ] `state_view.py` has no `MarketReplayBook` import.
