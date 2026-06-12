# W3: Engine Contract

**Status**: DONE
**Entry**:
Optimized Python reference engine is stable.
**Exit**:
Backtesting code can run against an explicit Python reference backend contract and parity fixture harness.
**Parallelization**:
2 parallel tracks: Track A = backend protocol/adapter, Track B = parity test harness; final contract docs join both.
**Deliverables**:
D3

## Tickets
- S3.1-engine-protocol.md
- S3.2-python-reference-backend.md
- S3.3-parity-harness.md
- S3.4-contract-documentation.md

## Exit Criteria
- [x] Contract covers market events, order actions, fills, and snapshots.
- [x] Python backend passes existing golden fixtures through the contract.
- [x] Strategy/adapters remain decoupled from compiled implementation details.

## Working Notes
- 2026-06-12: Started W3 execution.
- 2026-06-12: Added `ReplayEngineBackend` protocol and `PythonReplayEngine`.
- 2026-06-12: Added backend parity harness using the golden replay fixtures;
  optional compiled backend currently skips cleanly.
- 2026-06-12: Added `docs/replay_engine_transition.md`.
- 2026-06-12: Full validation passed:
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
  -> 45 tests passing, 1 expected compiled-backend skip.
