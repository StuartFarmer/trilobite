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

Use a plain dict-backed event until stronger typing is needed.

```python
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Event:
    ts_ns: int
    type: str
    payload: dict[str, Any] = field(default_factory=dict)

    symbol: str | None = None
    source: str | None = None
    seq: int | None = None
    meta: dict[str, Any] = field(default_factory=dict)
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
        return {
            "type": "limit",
            "ts_ns": event.ts_ns,
            "order_id": order_id,
            "side": "bid",
            "price": bid,
            "qty": self.qty,
        }
```

## Backtester Loop

```python
strategy.on_start(engine.view())

for event in events:
    engine.apply_event(event)

    actions = normalize_actions(strategy.on_event(event, engine.view()))

    for action in actions:
        engine.apply_order_action(action)

strategy.on_stop(engine.view())
```

## Read-Only State View

The strategy should receive a read-only state view, not the mutable book/engine.

Initial state view methods can stay small:

```python
class MarketStateView:
    def best_bid(self): ...
    def best_ask(self): ...
    def level_qty(self, side: str, price: int): ...
    def snapshot_level(self, side: str, price: int): ...
    def order(self, order_id: int): ...
    def open_orders(self): ...
    def position(self): ...
    def realized_pnl(self): ...
```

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

