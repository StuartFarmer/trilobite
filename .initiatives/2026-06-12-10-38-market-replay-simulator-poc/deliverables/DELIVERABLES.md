# Deliverables

## D1: Minimal Python Simulator Scaffold
**Outcome**:
A small, importable Python package and test scaffold exists for the POC.
**Demo**:
```bash
python -m pytest
```
**Acceptance Checks**:
- [x] Package modules import without side effects.
- [x] Test runner discovers and runs the POC test suite.
**Dependencies**:
None.
**Notes**:
Keep the scaffold intentionally light. The POC is behavioral, not packaging-heavy.
Verified with `PYTHONPATH=src python3 -m unittest discover -s tests`; `pytest` is not installed locally.

## D2: Canonical Market And Order Event Model
**Outcome**:
The simulator has explicit dataclasses/enums for market-data replay events and our order-action events.
**Demo**:
```bash
python -m pytest tests/test_events.py
```
**Acceptance Checks**:
- [x] Book-level set/delete and trade events are separate from order actions.
- [x] Prices, quantities, and timestamps are represented as integers.
**Dependencies**:
D1.
**Notes**:
This deliverable prevents conflating public market data with strategy order commands.
Implemented in `src/trilobite_sim/events.py`.

## D3: Synthetic Queue Mechanics
**Outcome**:
A Lobster-inspired price-level queue supports `Market` chunks, `Us` chunks, placement models, cancellation policies, and trade consumption.
**Demo**:
```bash
python -m pytest tests/test_queue.py
```
**Acceptance Checks**:
- [x] Our orders can be inserted into aggregate market chunks.
- [x] Same-price adds append behind existing queue.
- [x] Pessimistic reductions remove behind us first.
- [x] Optimistic reductions remove ahead of us first.
- [x] Intermediate reductions split according to `optimistic_cancel_probability`.
- [x] Trades consume front-first and fill our chunks only when reached.
- [x] Partial fills preserve correct residual queue state.
**Dependencies**:
D1, D2.
**Notes**:
This is the highest-priority deliverable. It should be extremely tight and easy to inspect.
Implemented in `src/trilobite_sim/queue.py` and covered by `tests/test_queue.py`.
The cancel model is exposed as `optimistic_cancel_probability` in `[0, 1]`.

## D4: Market Replay Book And Strategy Loop
**Outcome**:
A replay engine applies canonical market events, calls a strategy hook, applies resulting order actions, and emits fills.
**Demo**:
```bash
python -m pytest tests/test_replay_loop.py
```
**Acceptance Checks**:
- [x] Market events update replay state in timestamp order.
- [x] Strategy receives each market event and current state.
- [x] Strategy order actions are accepted into the synthetic queue book.
- [x] Fills are emitted deterministically from later market events.
**Dependencies**:
D2, D3.
**Notes**:
The first strategy can be deliberately simple and deterministic.
Implemented with `MarketReplayBook`, `OneShotLimitStrategy`, and `run_replay`.

## D5: Example File Adapters And Merge Iterator
**Outcome**:
The provided JSONL order book and CSV trades examples can be parsed into canonical events and merged by normalized timestamp.
**Demo**:
```bash
python -m pytest tests/test_adapters.py tests/test_merge.py
```
**Acceptance Checks**:
- [x] Book snapshots/deltas normalize into book-level events.
- [x] Trades normalize into trade events.
- [x] The merge iterator preserves chronological order and file-order tie-breaking.
- [x] The adapter code is isolated from simulator core logic.
**Dependencies**:
D2.
**Notes**:
This proves the POC can consume the current sample data without making venue-specific assumptions part of the core.
Implemented in `src/trilobite_sim/adapters.py` and `src/trilobite_sim/merge.py`.
Covered by `tests/test_adapters.py` and `tests/test_merge.py`.

## D6: POC Documentation And Usage Example
**Outcome**:
The repo documents the POC architecture, assumptions, and a minimal runnable example.
**Demo**:
```bash
python examples/replay_poc.py
```
**Acceptance Checks**:
- [x] Documentation explains market-data events versus order actions.
- [x] Example demonstrates the envisioned strategy loop.
- [x] Known limitations and tunable queue assumptions are explicit.
**Dependencies**:
D1-D5.
**Notes**:
This should be concise enough to guide a later compiled implementation.
Implemented in `docs/market_replay_simulator_poc.md` and
`examples/replay_poc.py`. Covered by `tests/test_example.py`.
