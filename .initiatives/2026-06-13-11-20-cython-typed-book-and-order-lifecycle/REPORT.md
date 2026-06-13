# Analysis Report

## Current Shape

The current implementation has three layers:

- `src/trilobite_sim/*`: pure Python reference implementation and event/action dataclasses.
- `src/trilobite_sim/cython_events.py`: typed batch containers and adapters between Python objects and Cython-friendly arrays.
- `cython/trilobite_sim_cython/queue_backend.pyx`: Cython queue backend, typed queue internals, and batch replay entry points.

The Cython backend already uses typed queue arrays inside each price level, but the side books are still Python dictionaries mapping price to level state. That means the hottest parts of book access still cross through Python object machinery:

- creating/deleting price levels,
- finding the best bid/ask,
- locating the level for a new user order,
- scanning levels during crossing or market-order execution.

The current compiled path is a strong POC but not yet the full simulator core.

## Gap 1: Python Dicts For Book Levels

Current issue:

- `_bids` and `_asks` are Python dict-like structures in the Cython backend.
- Dict lookup is convenient but expensive compared to typed storage.
- Best-price behavior is not naturally encoded by the storage itself.

Implementation direction:

- Add a typed side-book container in Cython.
- Store prices and level pointers/records in typed arrays or C++ containers.
- Preserve deterministic best bid/ask traversal.
- Keep an adapter that can expose snapshots for tests and notebooks.

Likely first implementation:

- Use `libcpp.map` as the conservative typed starting point.
- For bids, either store negated prices or traverse reverse iterators.
- For asks, use natural ascending price order.
- Once semantics are proven, benchmark whether a price-indexed dense array or custom sorted vector is worth adding.

Why `map` first:

- It avoids Python dict overhead.
- It naturally supports sparse price levels.
- It preserves ordered traversal.
- It is much easier to validate than a dense price ladder on the first pass.

## Gap 2: Market/Cancel/Replace/Reduce Lifecycle

Current issue:

- The compiled strategy loop primarily supports limit-order placement.
- The Python event model includes cancel action support, but replace/reduce semantics are not fully formalized as first-class actions.
- There is no central compiled order registry tracking order status and remaining quantity across fills and lifecycle actions.

Implementation direction:

- Add explicit lifecycle action types to the Python reference first when missing.
- Mirror those action types in typed Cython action batches.
- Add a compiled order registry keyed by `order_id`.
- Treat the Python reference as the source of truth for semantics.

Required order states:

- Open
- Partially filled
- Filled
- Cancelled
- Rejected or ignored for invalid lifecycle operations, if we choose a non-throwing simulator policy
- Replaced, if replacement creates a new effective queue position

Key semantic decisions:

- Market orders are taking liquidity and should emit taker fills at the maker price.
- Cancel should remove the user order from its current queue state and prevent future fills.
- Reduce should lower remaining quantity without improving queue position.
- Replace should be explicit about whether price changes lose queue priority. Initial simulator semantics should assume a price-changing replace loses priority and re-enters at the new price; same-price quantity reductions keep priority.

## Risks

- Best bid/ask parity can drift if typed traversal differs from the Python path.
- Replace/reduce semantics need to be crisp before optimization, because ambiguity here creates misleading backtest fills.
- Order lifecycle bugs are high impact because they silently corrupt PnL.
- Typed Cython code can become difficult to debug unless the Python reference remains simple and heavily tested.

## Recommended Design

Build this as a parallel backend:

- Keep `CythonReplayEngine` stable for current notebooks/tests.
- Add a new typed engine class or typed mode, for example `CythonTypedReplayEngine`.
- Add shared parity fixtures that run the same event/action stream through Python, dict-backed Cython, and typed Cython where applicable.
- Promote the typed backend only after tests and benchmarks are clean.

