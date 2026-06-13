# Analysis Report: Cython Full Queue Simulation

## Executive Summary
- The core challenge is not compiling Cython; it is choosing a Cython state
  layout that can match `PriceLevelQueue` and `MarketReplayBook` semantics.
- Golden replay parity is the correct first milestone because the repo already
  has compact fixtures covering pure market trades, maker fills, promotion, and
  reduction-then-fill behavior.
- Full queue simulation should not use Python callbacks per event; it should
  accept typed event/action buffers and return compact fill/snapshot outputs.
- The port should initially support only current behavior: book set/delete,
  public trades, limit-order insertion, queue reductions, fills, and snapshots.
- Cython must remain optional, with no-extension tests skipping cleanly.

## Findings

### 1. The Python Queue Model Has Richer Semantics Than the Current Cython Loop
- Evidence:
  - `src/trilobite_sim/queue.py` implements `PriceLevelQueue` with chunks,
    market/us ownership, placement splitting, market appends, reductions from
    front/back, and trade consumption.
  - `src/trilobite_sim/book.py` promotes pure market levels to queue levels when
    our order joins a price.
  - `cython/trilobite_sim_cython/typed_replay.pyx` currently tracks only best
    bid/ask and emits quoteable-spread action rows.
- Impact:
  - The existing Cython state is insufficient for order-entry simulation.
    Porting queue behavior requires a dedicated Cython state model.
- Recommendation:
  - Design `CythonPriceLevelQueue` and `CythonReplayBook` internals explicitly,
    instead of stretching the current signal loop.
- Risk:
  - A naive port that uses Python lists/dicts heavily may compile but fail to
    deliver meaningful speedups.

### 2. Fixture Parity Already Defines the First Correctness Contract
- Evidence:
  - `tests/fixtures/golden_replay/*.json` cover `pure_market_trade`,
    `promotion_maker_fill`, and `reduction_then_fill`.
  - `tests/test_golden_replay.py` asserts expected fills and snapshots for the
    Python reference book.
  - `tests/test_engine_backend_contract.py` already compares a backend against
    the same fixtures and supports optional compiled backends.
- Impact:
  - The Cython backend can reuse the existing backend-contract pattern rather
    than inventing a new test shape.
- Recommendation:
  - Make the first full-queue Cython milestone pass these fixtures, then expand
    fixture coverage.
- Risk:
  - Current fixtures are necessary but not sufficient. They do not cover every
    multi-level, delete, ask-side, or multiple-order edge case.

### 3. The Queue Chunk Representation Is the Most Important Design Decision
- Evidence:
  - Python uses `deque[QueueChunk]` and deletes arbitrary market chunks from
    front or back depending on reduction policy.
  - `reduce_market(...)` must never delete our chunks.
  - `consume_trade(...)` walks front-first and emits maker fills for our chunks.
- Impact:
  - Cython needs efficient chunk insertion, deletion, and front/back search over
    mixed market/us chunks.
- Recommendation:
  - Start with a simple Cython extension type holding parallel primitive arrays
    for chunk owner, qty, and order_id, with explicit compaction operations.
    Optimize only after parity.
- Risk:
  - Over-optimizing the initial representation could make correctness difficult
    to audit. Under-designing it could require immediate rewrites.

### 4. Book-Level State Needs a Clear Pure-Level Versus Queue-Level Split
- Evidence:
  - `BookLevelState` stores aggregate `market_qty` until an order promotes the
    level into `PriceLevelQueue`.
  - `apply_book_event(...)` has different behavior for pure levels and promoted
    queue levels.
  - Pure market trade consumption reduces aggregate market quantity without
    emitting fills.
- Impact:
  - Cython must preserve the pure-level fast path or it will lose an important
    performance advantage and risk parity bugs.
- Recommendation:
  - Model book state with explicit per-side price maps and a promoted-level flag
    or separate queue pointer/state.
- Risk:
  - Python dictionary use in Cython may be acceptable initially, but it can hide
    performance bottlenecks if every operation remains Python-object heavy.

### 5. The Backend Contract Should Be Extended Carefully for Cython
- Evidence:
  - `tests/test_engine_backend_contract.py` currently checks optional
    `trilobite_sim_compiled.CompiledReplayEngine`.
  - The Cython package is currently separate under `trilobite_sim_cython` and
    uses skip-when-unbuilt tests.
- Impact:
  - There is not yet a standardized optional backend contract for Cython.
- Recommendation:
  - Add a Cython backend contract surface mirroring `PythonReplayEngine`:
    construction with `QueueConfig`, `apply_market_event`, `apply_order_action`,
    and `snapshot`.
- Risk:
  - If Cython exposes only batch APIs, it may not fit the existing contract.
    A thin Python wrapper around batch/core Cython functions may be needed for
    parity tests.

### 6. Full Queue Simulation Must Preserve the Existing Fee-Relevant Semantics
- Evidence:
  - Existing fills from `consume_trade(...)` are maker fills with maker-price
    behavior implied by fill price equal to resting order price.
  - User direction earlier emphasized maker versus taker distinction and keeping
    current limit-order behavior before adding reduce/modify.
- Impact:
  - Cython fills must preserve maker flag, resting side, price, quantity, and
    order id exactly.
- Recommendation:
  - Treat fill row shape as a first-class output contract, not an incidental
    Python object conversion detail.
- Risk:
  - Fill materialization after a compiled loop can blur whether the hot path
    produced correct primitive rows.

## Quick Wins
- Reuse the current golden replay fixtures and backend-contract helper logic.
- Add Cython queue unit tests mirroring `tests/test_queue.py` before full book tests.
- Keep pure-market level handling separate from promoted queue handling.
- Return primitive fill rows first, then materialize Python test objects only outside the hot path.

## Medium Changes
- Add Cython extension types for price-level queues and replay book state.
- Add typed order-action buffers alongside typed market-event buffers.
- Add a Cython backend wrapper that can run existing fixture steps one by one.
- Add expanded fixtures for ask side, deletes after promotion, multiple our orders, and exhausted reductions.

## High-Risk Decisions
- Whether Cython book state should use Python dicts keyed by price for the first parity pass or a custom typed map.
- Whether to implement one-step backend methods for contract parity first or batch replay first.
- Whether to port snapshot generation directly in Cython or expose primitive chunk buffers and format snapshots in Python.
- Whether Cython remains a strategy-kernel lane or becomes a full simulator lane after performance data.

## Guardrails
- Do not chase performance before fixture parity.
- Do not call arbitrary Python strategy callbacks from the compiled queue loop.
- Do not add Cython as a mandatory dependency for the default test suite.
- Do not expand scope to modify/replace/reduce actions until current limit-order behavior is stable.
- Keep Python reference and golden fixtures as the source of truth.
