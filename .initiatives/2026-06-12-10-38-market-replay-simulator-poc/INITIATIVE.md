# Initiative: Market Replay Simulator POC

## Stack
- Language: Python for the proof of concept; C/Rust references are present but not the POC target.
- Package manager: None currently detected at repo root.
- Test runner: None currently detected; recommended POC runner is `pytest`.
- Build: None currently detected.
- UI: None.
- CI: None currently detected.

## Goal

Design a simple, clean Python proof of concept for a market replay simulator that consumes market-data events, lets a strategy emit order actions, and simulates our orders in a synthetic queue book with tunable optimistic/pessimistic queue behavior.

## Problem Statement

The repo currently has C matching-engine reference code, local Lobster reference docs, and example market-data files, but no implementation scaffold for replaying L2 data or proving synthetic queue mechanics. The next implementation needs to distinguish public market-data replay from our strategy's order-entry actions while still supporting the intended loop:

```python
for event in event_file:
    process(event)
    action = strategy(event)
    if action is not None:
        process(action)
```

The critical risk is not raw performance yet. The critical risk is whether queue insertion, L2 adds/reductions, trade consumption, and optimistic/pessimistic cancellation policies behave exactly as intended.

## Success Definition

A future implementation plan should produce a Python POC that:

- Parses or constructs canonical market-data events.
- Maintains a replay book from L2 book-level updates and trades.
- Maintains synthetic price-level queues with `Market` chunks and `Us` chunks.
- Allows a simple strategy callback to submit order actions during replay.
- Emits fills for our orders with clear maker/taker semantics.
- Has tight unit tests for queue mechanics before any compiled-code optimization.

## Non-Goals

- Reconstructing true exchange order-level state from L2/MBP data.
- Optimizing in C/Rust before behavior is proven.
- Building a complete portfolio/PnL/fee system.
- Supporting multiple symbols in the first POC.
- Supporting every venue format directly in core simulator logic.

## Constraints

- Current example files are aggregate market data, not L3/MBO order-level data.
- `order_book_example.jsonl` contains snapshot/delta L2 book data for `BTCUSDT`.
- `trades_example.csv` contains trade prints for `BTCUSDT`.
- The root repo has no Python packaging or test setup yet.
- `.external/lobster` is intentionally local/ignored reference material and should not become committed source.
- Existing docs under `docs/` are currently untracked and should be preserved.

## Assumptions

- Python is acceptable for the behavioral POC.
- The first implementation can use the Python standard library plus `pytest` if a test dependency is added.
- Prices and quantities should be normalized to integers before simulation.
- L2 reductions are modeled, not treated as known individual order cancels.
- The queue model should be explicitly tunable between pessimistic, neutral, and optimistic behavior.

## Risk Posture

Favor correctness, clarity, and testability over speed. The POC should be small enough to audit line by line and heavily tested around queue edge cases. Optimization should wait until the simulator's behavioral semantics are proven.

## Next Step

Run planning for this initiative.
