# W2: Replay Loop And Strategy Hook

**Status**: TODO
**Entry**:
Core events and queue mechanics are tested.
**Exit**:
The replay loop can process canonical market events, call a strategy, process order actions, and emit deterministic fills.
**Parallelization**:
2 parallel tracks after W1: Track A = replay state engine, Track B = strategy/action protocol; then 1 join ticket for integration tests.
**Deliverables**:
D4

## Tickets
- S2.1-market-replay-book.md
- S2.2-strategy-action-protocol.md
- S2.3-replay-loop-integration.md

## Exit Criteria
- [ ] A deterministic toy strategy can insert an order during replay.
- [ ] Later market events can fill that order through queue mechanics.
- [ ] Replay tests prove ordering and emitted fill semantics.
