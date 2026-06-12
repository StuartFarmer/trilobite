# W2: Replay Loop And Strategy Hook

**Status**: DONE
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
- [x] A deterministic toy strategy can insert an order during replay.
- [x] Later market events can fill that order through queue mechanics.
- [x] Replay tests prove ordering and emitted fill semantics.

## Working Notes
- 2026-06-12: Started W2 execution.
- 2026-06-12: Implemented `MarketReplayBook`, strategy protocol, and replay runner.
- 2026-06-12: `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests` passes 32 tests.
