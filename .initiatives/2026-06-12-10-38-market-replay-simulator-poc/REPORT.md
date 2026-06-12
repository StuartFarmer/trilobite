# Analysis Report: Market Replay Simulator POC

## Executive Summary

- The POC must model two event domains explicitly: public market-data events and our strategy-generated order actions.
- The queue simulator should start as a Lobster-inspired synthetic queue book rather than as raw Lobster integration.
- Tight queue tests are the highest-leverage work because wrong fill mechanics would invalidate later compiled optimization.
- Venue-specific parsing should live behind adapters so the core simulator consumes canonical events.
- The repo needs a minimal Python/test scaffold before implementation can be kept clean.

## Findings

### 1. Market data is not order-entry data

- Evidence:
  - `order_book_example.jsonl` rows are `snapshot`/`delta` messages with aggregate bid/ask arrays under `data.b` and `data.a`.
  - `trades_example.csv` rows contain public trade prints with fields like `timestamp`, `side`, `size`, `price`, and `trdMatchID`.
  - `docs/lobster_repo_analysis.md` documents Lobster's native inputs as `OrderType::Limit`, `OrderType::Market`, and `OrderType::Cancel`.
- Impact:
  - The example files cannot be fed directly into a CLOB matching engine as if they were individual participant orders.
  - The simulator needs a market replay layer plus a separate order-action layer for our strategy.
- Recommendation:
  - Define canonical market-data event types for book-level set/delete and trade prints, and define separate order-action types for our own submissions/cancels.
- Risk:
  - Collapsing these domains would double-count trades or invent false order lifecycle information.

### 2. Synthetic queues are the right behavioral model for L2 replay

- Evidence:
  - The conversation established the desired queue shape as `[Market chunk][Us order][Market chunk]` inside an aggregate L2 level.
  - `docs/lobster_repo_analysis.md` records Lobster's price-time queue semantics as the functional reference.
- Impact:
  - A synthetic queue book can preserve price-time behavior for our orders while acknowledging that market chunks are inferred from L2 updates.
- Recommendation:
  - Implement `QueueChunk` values owned by `Market` or `Us`, held in per-price `deque` queues.
  - L2 increases append `Market` chunks; our passive orders insert according to a placement model; trades consume front-first; reductions apply a configurable cancellation policy.
- Risk:
  - A compressed `qty_ahead` model would be simpler but less aligned with Lobster-like queue behavior and harder to extend to multiple same-level orders.

### 3. Queue mechanics require narrow, exhaustive tests

- Evidence:
  - The user explicitly called out that optimizing without knowing queue mechanics work would make no sense.
  - Queue policy decisions include pessimistic removal behind us first, optimistic removal ahead first, and future neutral split/sampling behavior.
- Impact:
  - Most simulator credibility depends on edge cases: partial fills, reductions crossing our chunk, same-price adds, multiple our-orders, and trade versus cancel semantics.
- Recommendation:
  - Prioritize isolated tests for price-level queues before parser or strategy-loop integration tests.
- Risk:
  - Broad replay tests could pass while subtle queue semantics are wrong.

### 4. Venue adapters should normalize raw files into canonical events

- Evidence:
  - `order_book_example.jsonl` uses JSONL with millisecond timestamps and Bybit-like fields such as `topic`, `type`, `ts`, `cts`, `data.u`, and `data.seq`.
  - `trades_example.csv` uses decimal-second timestamps and CSV fields including `tickDirection`, `grossValue`, and `RPI`.
- Impact:
  - Hard-coding these shapes into the simulator core would make later venue support brittle.
- Recommendation:
  - Keep parsing in `adapters/` and feed the simulator only canonical integer-normalized events.
- Risk:
  - Without adapter boundaries, every new venue format will leak into queue and strategy logic.

### 5. Repo has documentation but no Python scaffold

- Evidence:
  - Root contains `README.md`, `engine.c`, `docs/`, `order_book_example.jsonl`, and `trades_example.csv`.
  - No `pyproject.toml`, `pytest.ini`, or Python package source directory exists.
- Impact:
  - Implementation work needs to introduce structure before tests can run consistently.
- Recommendation:
  - Add a minimal Python package layout and test suite, keeping dependencies minimal.
- Risk:
  - Ad hoc scripts would make queue mechanics harder to test and later port.

## Quick Wins

- Create a canonical event model with dataclasses/enums.
- Create a standalone synthetic price-level queue class and test it exhaustively.
- Add a tiny strategy protocol with a no-op strategy and one deterministic toy strategy.

## Medium Changes

- Implement JSONL/CSV venue adapters for the provided example files.
- Implement the zipped/seesaw merge iterator over sorted market-data streams.
- Add a replay engine that applies market events, invokes strategy, and applies resulting order actions.

## High-Risk Decisions

- Whether to integrate raw Lobster now versus implement a small Python synthetic queue book first.
- Which timestamp source to use for book data (`ts` versus `cts`) in the adapter.
- How to interpret trade `side` for taker/aggressor semantics without venue documentation.
- How pessimistic the default cancellation policy should be.

## Guardrails

- Keep market-data events separate from our order-action events.
- Do not use floating point inside queue state; normalize to integer ticks/units at adapter boundaries.
- Do not optimize before queue behavior is covered by focused tests.
- Treat L2-derived market chunks as modeled quantities, not true order identities.
- Keep `.external/lobster` as reference material only.
