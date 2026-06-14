# Cython Lifecycle Backend

This document records the current simulator semantics for the Cython queue backend and the matching Python reference.

## Backend Paths

- `PythonReplayEngine` is the reference implementation.
- `CythonReplayEngine` mirrors the reference with Cython queue mechanics.
- `run_queue_replay_batches()` runs typed market/action arrays through the Cython replay path.
- `CythonTypedReplayEngine` uses typed price-level lookup plus `CythonOrderRegistry` for lifecycle lookup.
- `run_typed_queue_replay_batches()` runs typed market/action arrays through the typed replay engine.
- `CythonTypedBook` is a typed book-level market-data store for set/delete updates and best-price traversal. It is not yet the full queue replay engine.

## Supported Actions

The strategy loop can emit:

- `LimitOrderAction`
- `MarketOrderAction`
- `CancelOrderAction`
- `ReduceOrderAction`
- `ReplaceOrderAction`

The typed action batch encodes these as:

- `ACTION_LIMIT = 1`
- `ACTION_MARKET = 2`
- `ACTION_CANCEL = 3`
- `ACTION_REDUCE = 4`
- `ACTION_REPLACE = 5`

## Market Orders

Market orders take liquidity from the opposite side of the book.

- A buy market order consumes asks from the best ask upward.
- A sell market order consumes bids from the best bid downward.
- Taker fills are emitted at maker prices with `maker=False`.
- If a market order crosses one of our resting orders, that resting order also emits its normal maker fill.
- If there is not enough liquidity, the market order is partially filled and the remainder is dropped by the simulator.

## Cancels

`CancelOrderAction` removes one live user order chunk from its price-level queue.

- Cancelling an unknown order is a deterministic no-op.
- Cancelling an already-filled order is a no-op because the live chunk no longer exists.
- Cancels do not affect modeled market chunks.

## Reduces

`ReduceOrderAction.qty` means the quantity to remove from the current remaining order.

- Reductions keep queue priority.
- If the reduction is smaller than remaining quantity, the user chunk is reduced in place.
- If the reduction is greater than or equal to remaining quantity, the user chunk is removed.
- Reducing an unknown order is a deterministic no-op.

## Replaces

`ReplaceOrderAction.qty` is the new desired resting quantity.

- Same-side, same-price replacement to a lower or equal quantity keeps queue priority.
- Same-side, same-price replacement to a larger quantity is treated as cancel-plus-new and loses priority.
- Price-changing replacement is treated as cancel-plus-new and loses priority.
- Side-changing replacement is treated as cancel-plus-new.
- Replacing an unknown order is a deterministic no-op.

These are simulator semantics, not venue-specific order-entry rules. Later venue adapters can choose stricter validation if required.

## Current Limitations

- The compatibility `CythonReplayEngine` still uses Python dictionaries for queue-bearing price-level state.
- `CythonTypedReplayEngine` is the typed full-queue path, but the older `CythonReplayEngine` remains available for compatibility and comparison.
- Queue-bearing levels in `CythonTypedReplayEngine` use typed price indexes and Python-owned Cython queue objects. The next deeper optimization would move the queue object references into a more compact typed storage layout.
- Replace/reduce behavior is intentionally generic and should be revisited for venue-specific semantics.
