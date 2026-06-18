# Strategy Loop MVP

This document captures the simplest API direction for strategy integration.

## System Flow

1. Data prep happens outside the Cython backtester.
   - It creates timestamp-ordered events.
   - Events can represent order book updates, trades, timers, system signals, fills, or any future source.
2. Events stream into the backtester.
   - The backtester applies each event to market/account/order state when the event is relevant to the simulator.
   - The resulting state is exposed to the strategy through a read-only view.
3. The strategy receives the event and state view.
   - Strategy-owned context lives inside the strategy class.
   - The strategy cannot mutate backtester state directly.
4. The strategy emits zero or more actions.
   - The backtester normalizes and executes those actions.
   - All simulator mutations happen through returned actions.

## Event MVP

Use the plain dict-backed `Event` in `trilobite_sim.events` until stronger typing is needed.

```python
from trilobite_sim.events import Event
```

Required common fields:

- `ts_ns`: event timestamp in nanoseconds.
- `type`: string event identifier, for example `book_level`, `trade`, `timer`, `fill`, or a venue-specific/custom name.
- `payload`: event-specific data.

Optional common fields:

- `symbol`: logical symbol or instrument id.
- `source`: feed, venue, adapter, or synthetic source.
- `seq`: source sequence number if available.
- `meta`: extra routing/provenance/debug data.

Example:

```python
Event(
    ts_ns=100,
    type="book_level",
    symbol="ES",
    source="cme",
    payload={
        "side": "bid",
        "price": 500000,
        "qty": 10,
        "action": "set",
    },
)
```

## Strategy API MVP

```python
class Strategy:
    def on_start(self, state):
        pass

    def on_event(self, event: Event, state):
        return None  # one action, list/tuple of actions, or None

    def on_stop(self, state):
        pass
```

The strategy owns its own context:

```python
from trilobite_sim.events import LimitOrderAction, Side


class JoinBestBid:
    def __init__(self, qty: int) -> None:
        self.qty = qty
        self.next_order_id = 1
        self.has_order = False

    def on_event(self, event, state):
        if self.has_order:
            return None
        bid = state.best_bid()
        ask = state.best_ask()
        if bid is None or ask is None:
            return None
        if ask - bid > 2:
            return None

        order_id = self.next_order_id
        self.next_order_id += 1
        self.has_order = True
        return LimitOrderAction(
            ts_ns=event.ts_ns,
            order_id=order_id,
            side=Side.BID,
            price=bid,
            qty=self.qty,
        )
```

## Backtester Loop

```python
from trilobite_sim.engine import create_replay_engine
from trilobite_sim.replay import run_strategy_loop


result = run_strategy_loop(
    events,
    strategy=JoinBestBid(qty=3),
    engine=create_replay_engine("cython"),
)
```

## Read-Only State View

The strategy receives a read-only state view, not the mutable book/engine.

Initial state view methods can stay small:

```python
from trilobite_sim.state_view import MarketStateView
```

The current `EngineStateView` supports:

- `best_bid()`
- `best_ask()`
- `level_qty(side, price)`
- `snapshot_level(side, price)`
- `order(order_id)`
- `open_orders()`
- `position()`
- `realized_pnl()`

`order`, `open_orders`, `position`, and `realized_pnl` are deterministic placeholders until account/order state is modeled at that layer.

## Generic Event Policy

Known generic market events are adapted by type:

- `book_level` -> `BookLevelEvent`
- `trade` -> `TradeEvent`

Unknown generic event types are no-ops for the market state in the MVP, but they are still delivered to strategies.

Malformed known event payloads raise clear errors.

## Action Policy

Strategies currently return canonical action dataclasses:

- `LimitOrderAction`
- `MarketOrderAction`
- `CancelOrderAction`
- `ReduceOrderAction`
- `ReplaceOrderAction`

The loop accepts:

- `None`
- one action
- a list of actions
- a tuple of actions

Returned action sequences execute in returned order.

## Why This MVP

- Arbitrary event payloads work immediately.
- Feed-specific adapters can emit plain `Event`.
- Strategy authors can inspect `event.type` and `event.payload`.
- The strategy can keep internal state without mutating the simulator.
- Later hot paths can convert known event/action types into typed Python dataclasses or Cython structs.

## Future Tightening

Later versions can add:

- typed payload classes for common event types;
- typed action classes or compact action batches;
- event schemas per venue/source;
- strategy lifecycle events such as fills, order acknowledgements, timers, and risk updates;
- backend-specific fast paths for known event families.
