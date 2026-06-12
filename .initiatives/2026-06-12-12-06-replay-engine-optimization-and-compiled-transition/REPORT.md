# Analysis Report: Replay Engine Optimization And Compiled Transition

## Executive Summary
- The highest-impact optimization is a pure-market level representation that avoids chunk queues until our order joins a price.
- The current benchmark harness is useful, but it needs golden fixture coverage before it can safely guide a compiled implementation.
- Rust + PyO3 is the best compiled direction, but only after Python semantics are frozen and parity-tested.
- Adapter parsing is slower than core merge/trade handling, but it is not the blocker for optimizing the replay kernel.

## Findings

### 1. Pure-market levels pay mixed-queue costs on the common path
- Evidence:
  - `src/trilobite_sim/book.py` stores all active prices as `PriceLevelQueue` instances in `_bids` and `_asks`.
  - `apply_book_event()` always calls queue methods for existing levels, even when `our_qty() == 0`.
  - The optimized benchmark shows `full_replay_noop` at about 1.40M events/sec and `apply_book_updates` at about 1.60M events/sec.
  - The latest profile still ranks `book.py:61(apply_book_event)`, `queue.py:122(reduce_market)`, and `queue.py:221(_remove_market)` as the dominant full-replay costs.
- Impact:
  - Public L2 replay spends most of its time maintaining queue machinery for levels where no strategy order exists.
  - This caps Python throughput before strategy logic, fills, or portfolio work are added.
- Recommendation:
  - Introduce a `BookLevelState` or equivalent that stores `market_qty` as a plain integer while the level is pure market.
  - Lazily promote the level to `PriceLevelQueue` only when our order joins that price.
  - Demote back to pure or empty state when all strategy-order quantity leaves a level, if doing so is simple and behaviorally safe.
- Risk:
  - State transitions between pure and mixed levels can introduce subtle fill or snapshot drift if not covered by golden tests.

### 2. The behavior contract exists in tests, but not yet as cross-engine fixtures
- Evidence:
  - `tests/test_queue.py`, `tests/test_book.py`, and `tests/test_replay_loop.py` cover placement, reductions, trade consumption, and strategy-loop ordering.
  - There is no fixture file that encodes a replay input and exact expected fills/final state independent of Python object internals.
- Impact:
  - The Python implementation is testable, but a compiled implementation would need either duplicated test logic or a stronger parity harness.
  - Without golden fixtures, the compiled transition risks matching the shape of the API while drifting on edge-case semantics.
- Recommendation:
  - Add small golden replay scenarios using canonical events plus expected fills and final snapshots.
  - Use the same fixtures against the Python engine now and the compiled engine later.
- Risk:
  - Poorly chosen fixtures can overfit trivial paths and miss mixed queue transitions.

### 3. The benchmark harness is good enough for direction, but not yet a regression gate
- Evidence:
  - `benchmarks/replay_perf.py` isolates `apply_book_updates`, `trade_misses`, `trade_consumes_market`, `full_replay_noop`, `merge_streams`, and `parse_sample_files`.
  - It prints local throughput but does not save baselines, compare before/after, or expose focused pure-vs-mixed workload cases.
- Impact:
  - Benchmark output guided the first optimization, but future changes need clearer before/after comparisons.
  - A pure-market fast path needs explicit benchmark cases for pure levels, promoted mixed levels, and trade consumption.
- Recommendation:
  - Extend the benchmark with pure-market, promotion, and mixed-queue workloads.
  - Keep it as an operator-run benchmark rather than a strict CI gate until environment variance is understood.
- Risk:
  - Over-indexing on one synthetic pattern could optimize the wrong thing for real replay distributions.

### 4. Rust + PyO3 is a strong compiled path, but should not start with a full rewrite
- Evidence:
  - `.external/lobster/Cargo.toml` and prior repo analysis show a Rust order book implementation is already the closest conceptual reference.
  - Current Python modules cleanly separate events, queue, book, replay, strategy, adapters, and merge.
  - The hot path is bounded to book/queue methods, not the whole system.
- Impact:
  - A compiled kernel can target the performance-critical surface while Python remains useful for adapters, strategies, tests, and orchestration.
  - A full rewrite would increase risk before the exact semantics are frozen.
- Recommendation:
  - Define a narrow engine trait/API around book events, trade events, limit orders, fills, and snapshots.
  - Add a Python reference engine adapter first, then later a Rust/PyO3 engine behind the same contract.
- Risk:
  - Binding overhead can erase gains if Python calls into Rust per tiny operation without batching or an efficient replay API.

### 5. Adapter parsing is slower than core merge/trade paths, but it is a separate optimization lane
- Evidence:
  - Latest benchmark shows `parse_sample_files` around 0.43M events/sec, slower than `merge_streams` around 4.28M/sec and `trade_misses` around 4.75M/sec.
  - `src/trilobite_sim/adapters.py` intentionally uses `json`, `csv`, and `Decimal` for correctness and clarity.
- Impact:
  - File parsing may dominate end-to-end runs if replay streams are not pre-serialized.
  - It should not block engine-kernel optimization because the future packed market-data stream can bypass JSON/CSV parsing.
- Recommendation:
  - Keep adapters correct and simple.
  - Defer adapter speedups until after packed event serialization is implemented.
- Risk:
  - Optimizing adapters prematurely could compromise normalization correctness while the core simulator is still evolving.

## Quick Wins
- Add a pure-market `BookLevelState` fast path.
- Add benchmark cases that separate pure-market updates from mixed queue updates.
- Add golden replay fixtures for current semantics.
- Avoid extending empty fill lists in the replay loop when no fills are possible.

## Medium Changes
- Introduce a stable engine contract that both Python and compiled implementations can satisfy.
- Add parity tests that run the same golden fixtures through any available engine backend.
- Add optional batched replay APIs to reduce future Python/Rust crossing overhead.

## High-Risk Decisions
- Choosing Rust/PyO3 versus C++/pybind11 before the engine contract is frozen.
- Demoting mixed queue levels back to pure state without enough edge-case coverage.
- Treating benchmark throughput as a hard guarantee across machines.

## Guardrails
- Preserve existing test expectations.
- Keep Python as the reference implementation through the first compiled backend.
- Optimize the common L2 pure-market path without weakening mixed queue semantics.
- Require parity fixtures before swapping engines in the strategy loop.
- Keep adapter parsing and engine-kernel optimization separate until packed market-data streams exist.
