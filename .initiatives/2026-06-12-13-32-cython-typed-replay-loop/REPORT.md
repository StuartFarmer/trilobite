# Analysis Report: Cython Typed Replay Loop

## Executive Summary
- The most important next step is a typed event-row contract for Cython; without
  that, compiled strategy objects remain trapped behind Python object dispatch.
- The existing benchmark already shows the right boundary: one Cython call over
  typed arrays is materially different from per-event callbacks.
- The Cython lane should not immediately duplicate the full Python queue book;
  start with replay/signal kernels and compact outputs, then expand toward
  order-entry simulation once the event transport is stable.
- Optional-extension behavior is already the right compatibility model and must
  be preserved.

## Findings

### 1. The Current Cython Prototype Proves Compatibility, Not Replay Throughput
- Evidence:
  - `cython/trilobite_sim_cython/strategies.pyx` exposes
    `CythonOneShotLimitStrategy.on_event(self, event, book)`.
  - `src/trilobite_sim/replay.py` still loops over Python `MarketEvent`
    objects and calls `strategy.on_event(event, book)` once per event.
  - `tests/test_cython_strategy.py` verifies that the Cython strategy can plug
    into the Python `run_replay(...)` contract.
- Impact:
  - This is useful for adoption, but it does not test the architecture needed
    for high event-rate replay.
- Recommendation:
  - Keep this compatibility path, but make the next Cython target a compiled
    loop over typed event buffers.
- Risk:
  - If the project optimizes this object-callback path, it will spend effort on
    the wrong performance boundary.

### 2. The Bulk Cython Kernel Is the Strongest Evidence for the Next Shape
- Evidence:
  - `count_quoteable_spreads(...)` in `strategies.pyx` accepts typed memoryviews.
  - `benchmarks/replay_perf.py` includes `python_spread_scan` and
    `cython_spread_scan`.
  - The latest local benchmark reported `python_spread_scan` around 26.4M/s and
    `cython_spread_scan` around 1.86B/s on the toy workload.
- Impact:
  - Cython can help when the Python boundary is crossed once per batch rather
    than once per event.
- Recommendation:
  - Define a typed event-row schema and batch runner before expanding strategy
    features.
- Risk:
  - The toy spread scan is simpler than book replay; the benchmark direction is
    valid, but absolute numbers should not be generalized.

### 3. The Repo Needs a Cython-Specific Event Transport Contract
- Evidence:
  - Existing events are Python dataclasses in `src/trilobite_sim/events.py`.
  - Earlier docs define packed market/order rows, but the current Cython module
    does not consume those row shapes.
  - `benchmarks/replay_perf.py` currently constructs `array("q", ...)` for
    spread scanning only.
- Impact:
  - Without a typed transport, each Cython experiment will invent its own input
    shape and parity will be hard to reason about.
- Recommendation:
  - Introduce a minimal typed market-event batch shape for Cython, with explicit
    field arrays or row arrays for timestamp, kind, side, price, and quantity.
- Risk:
  - Choosing the wrong shape can create churn when binary packed files arrive.
    Favor a simple adapter layer so the first Cython API is not overfit.

### 4. Full Queue Mechanics Should Follow, Not Lead
- Evidence:
  - Python queue mechanics live across `book.py` and `queue.py`, including
    placement, reduction, and trade consumption behavior.
  - Rust already implemented fixture-backed queue parity as a separate compiled
    lane.
  - The Cython extension currently has no book state beyond toy signal logic.
- Impact:
  - Porting the whole queue model immediately would create a large correctness
    burden before validating that Cython is the right strategy-authoring lane.
- Recommendation:
  - First implement a Cython market-data replay/signal loop and compact action
    emission. Use fixture parity and benchmarks to decide whether to port queue
    state next.
- Risk:
  - A signal-only loop is not a full backtest. The docs and benchmark names must
    be explicit to avoid overstating scope.

### 5. Optional Build Behavior Is Correct and Should Stay
- Evidence:
  - `tests/test_cython_strategy.py` skips when `trilobite_sim_cython` is not
    importable.
  - `.gitignore` excludes Cython-generated `.c`, `.so`, and build directories.
  - `docs/cython_strategy_path.md` documents the `uv run --with cython --with
    setuptools` build path.
- Impact:
  - Contributors without compiler tooling can still run the default suite.
- Recommendation:
  - Preserve skip-when-unbuilt tests and add built-extension tests only for the
    Cython path.
- Risk:
  - If Cython becomes mandatory too early, the repo becomes harder for Python
    users to run.

## Quick Wins
- Add a typed event-batch API using primitive arrays or memoryviews.
- Add a small Cython loop that computes spread/signal decisions over event
  batches.
- Add parity tests comparing Python and Cython signal outputs on deterministic
  fixtures.
- Add benchmark cases that separate input construction from compiled loop time.

## Medium Changes
- Add a compact action buffer output from the Cython loop.
- Add adapters from existing `BookLevelEvent` and `TradeEvent` objects into the
  typed Cython batch shape.
- Add a doc that maps the Cython batch fields to the packed event stream design.

## High-Risk Decisions
- Whether to port queue mechanics into Cython or keep Cython focused on strategy
  signal kernels.
- Whether to use struct arrays, parallel field arrays, NumPy arrays, or standard
  library `array` buffers as the first stable transport.
- Whether strategy authors write `.pyx` directly or use generated templates.

## Guardrails
- Do not benchmark Cython against Python until correctness parity is tested.
- Do not introduce mandatory Cython dependencies into the default test path.
- Do not optimize a per-event Python/Cython callback design.
- Keep Python reference behavior authoritative until compiled parity is proven.
