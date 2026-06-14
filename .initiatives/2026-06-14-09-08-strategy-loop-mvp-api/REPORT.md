# Analysis Report: Strategy Loop MVP API

## Executive Summary

- Highest impact: the current strategy protocol receives `MarketReplayBook` directly, which violates the desired read-only state boundary.
- High impact: the current replay loop only accepts `MarketEvent = BookLevelEvent | TradeEvent`, while the target architecture needs arbitrary event streams.
- Medium impact: current strategy output supports only one action or `None`, but the target loop requires one-or-many actions.
- Medium impact: existing Cython paths are optimized around typed market/action batches, so the MVP should add generic-event ergonomics without disrupting known hot paths.

## Findings

### 1. Strategies Currently Receive Mutable Backtester State

- Evidence:
  - `src/trilobite_sim/strategy.py` defines `Strategy.on_event(event: MarketEvent, book: MarketReplayBook)`.
  - `src/trilobite_sim/replay.py` calls `strategy.on_event(event, book)`.
- Impact:
  - Strategies can mutate the book directly instead of returning actions.
  - This breaks the intended invariant that all simulator state changes happen through the backtester.
  - It makes parity with compiled backends harder because strategies can depend on Python-only mutable internals.
- Recommendation:
  - Introduce a read-only state view and pass `strategy.on_event(event, state_view)`.
  - Keep existing book-backed strategy path only as a compatibility adapter if needed.
- Risk:
  - Existing tests/notebooks may expect a `MarketReplayBook`; preserve a compatibility strategy adapter until callers migrate.

### 2. Event Shape Is Too Market-Data Specific

- Evidence:
  - `src/trilobite_sim/events.py` defines `MarketEvent = BookLevelEvent | TradeEvent`.
  - `src/trilobite_sim/replay.py` dispatches only `BookLevelEvent` and `TradeEvent` in `_apply_market_event`.
- Impact:
  - Timer events, system events, fill events, custom feed events, and strategy/risk signals cannot enter the same loop without expanding the union repeatedly.
  - Data prep cannot emit arbitrary payloads cleanly.
- Recommendation:
  - Add an MVP `Event` dataclass with `ts_ns`, `type`, `payload`, optional `symbol`, `source`, `seq`, and `meta`.
  - Add adapters that map known `Event.type` values like `book_level` and `trade` into current canonical event handling.
- Risk:
  - Dict payloads can hide schema mistakes. Mitigate with validation for known event types and clear errors.

### 3. Strategy Output Is Too Narrow For Real Workflows

- Evidence:
  - `src/trilobite_sim/strategy.py` returns `OrderAction | None`.
  - `src/trilobite_sim/replay.py` stores a single `action` per event and applies it if present.
- Impact:
  - Strategies cannot atomically emit cancel-plus-replace, scale orders, or fan out risk actions from one event.
  - Workarounds would require strategy-local queues or external mutation channels.
- Recommendation:
  - Add `normalize_actions()` to accept `None`, a single action, or a sequence of actions.
  - Preserve deterministic execution order for returned sequences.
- Risk:
  - The order of multiple actions matters. It should be documented and tested as returned-order execution.

### 4. Current Engine Contract Is Market-Event Oriented

- Evidence:
  - `src/trilobite_sim/engine.py` defines `ReplayEngineBackend.apply_market_event(event: MarketEvent)`.
  - Cython backends mirror this split between market events and order actions.
- Impact:
  - The strategy-loop MVP needs a generic event ingestion point, but compiled engines still benefit from typed known-event dispatch.
- Recommendation:
  - Add a Python-level `apply_event(event)` facade that handles generic `Event` values and delegates known types to existing `apply_market_event`.
  - Do not remove `apply_market_event`; keep it as the fast/typed compatibility seam.
- Risk:
  - If generic events become the only path too early, Cython hot paths could regress. Keep generic event handling at the orchestration layer first.

### 5. Documentation Now Defines The MVP, But Code Does Not Yet Implement It

- Evidence:
  - `docs/strategy_loop_mvp.md` records the proposed generic event and strategy loop.
  - Current source still exposes the older protocol in `src/trilobite_sim/strategy.py`.
- Impact:
  - The desired design is clear, but implementation work remains to align code and tests.
- Recommendation:
  - Treat `docs/strategy_loop_mvp.md` as the reference for planning.
  - Add tests before changing the existing loop.
- Risk:
  - Divergence between docs and code can grow if planning does not happen soon.

## Quick Wins

- Add `Event` dataclass in a new module or `events.py`.
- Add `normalize_actions()` helper with focused unit tests.
- Add `MarketStateView` wrapper around `MarketReplayBook`.
- Add `Strategy` protocol lifecycle hooks without removing existing simple strategies.

## Medium Changes

- Add `run_strategy_loop()` or equivalent generic-event replay loop.
- Add known event adapters for `book_level` and `trade`.
- Update `NoopStrategy` and `OneShotLimitStrategy` to use the new state view.
- Add compatibility tests that old `BookLevelEvent`/`TradeEvent` behavior still matches.

## High-Risk Decisions

- Whether returned actions should remain dataclasses only or allow dict actions in the MVP.
- Whether strategy lifecycle callbacks should receive emitted fills as events in the same loop immediately or later.
- Whether the generic `Event` should live beside canonical market events or replace them at Python API boundaries.

## Guardrails

- Do not pass mutable `MarketReplayBook` to new-style strategies.
- Do not break existing Cython batch runners.
- Validate known dict payloads before applying them to the simulator.
- Keep action execution order deterministic.
- Keep the Python reference path as the semantic source of truth.

