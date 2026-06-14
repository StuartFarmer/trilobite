- Timestamp: 2026-06-14 09:08:15 CEST
- Topic title: Trilobite Strategy Loop MVP
- Summary: Captures the proposed simplest API for arbitrary events streaming into the backtester, strategy-owned context, read-only state access, and returned actions as the only mutation path.
- Key details:
  - Data prep creates timestamp-ordered arbitrary events.
  - Events use common fields plus a dict payload.
  - Strategies receive `(event, state_view)` and own their own runtime context.
  - Strategies cannot mutate backtester state directly.
  - Backtester applies events, exposes read-only state, normalizes returned actions, and executes them.
- Follow-ups:
  - Build the MVP event model, strategy protocol, state view, action normalization, and compatibility with current book/trade events.
  - Preserve the current typed/Cython paths while using adapters for known event/action families.

## Canonical Conversation Reference

> great. now lets think about the strategy loop. the flow of the system is like this:
>
> 1. data prep (happens outside of the cython backtesting)
> * this creates a list of events with payloads ordered by timestamps
> * events are completely arbitrary, but we have currently been developing under the assumption of orderbook updates and trades.
>
> 2. those events get streamed into the backtester which update the market state. that state will then be available to the strategy along with the event
>
> 3. the strategy then can do whatever it wants with the given input. it cannot modify external state in the backtester, however
>
> 4. the strategy outputs an action or set of actions which then are executed by the backtester
>
> sketch up a python api for a strategy class like this

*This is the API shape I would start with: strategy gets an arbitrary event plus a read-only view of backtester state, then returns zero or more actions.*

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol, Sequence, runtime_checkable


@dataclass(frozen=True, slots=True)
class StrategyContext:
    ts_ns: int
    symbol: str | None = None


@runtime_checkable
class MarketStateView(Protocol):
    """Read-only view exposed by the backtester."""

    def best_bid(self) -> int | None: ...
    def best_ask(self) -> int | None: ...

    def level_qty(self, side: str, price: int) -> int: ...
    def snapshot_level(self, side: str, price: int) -> tuple[tuple[str, int, int | None], ...]: ...

    def open_orders(self) -> tuple[object, ...]: ...
    def order(self, order_id: int) -> object | None: ...

    def position(self) -> int: ...
    def realized_pnl(self) -> int | float: ...


class StrategyAction(Protocol):
    ts_ns: int
    order_id: int


class StrategyEvent(Protocol):
    ts_ns: int


class Strategy(Protocol):
    """User strategy contract."""

    def on_event(
        self,
        event: StrategyEvent,
        state: MarketStateView,
        ctx: StrategyContext,
    ) -> StrategyAction | Sequence[StrategyAction] | None:
        ...
```

Backtester loop shape:

```python
for event in event_stream:
    fills_from_market = engine.apply_market_event(event)

    ctx = StrategyContext(ts_ns=event.ts_ns, symbol=symbol)
    action_or_actions = strategy.on_event(event, engine.view(), ctx)

    for action in normalize_actions(action_or_actions):
        fills_from_action = engine.apply_order_action(action)
```

Key design point: `engine.view()` should not expose the mutable engine/book. It should expose a read-only wrapper. The strategy can keep its own internal state, but it cannot mutate the backtester directly. All mutations must go through returned actions.

---

> great. except that strategy context lives in the strategy class. also, we will have to define some generic-ish type of event like:
>
> type Event:
>     ts
>     type / identifier (enum or string)
>     other variables that all events have no matter what? (source, symbol, etc)
>     EventPayload<T> <- the unique characteristics of the event itself as each event is differnet

Agreed. I would move runtime/context ownership into the strategy instance and make the backtester pass only:

```python
strategy.on_event(event, state_view) -> actions
```

A clean generic event shape:

```python
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Generic, Mapping, Protocol, TypeVar


class EventType(str, Enum):
    BOOK_LEVEL = "book_level"
    TRADE = "trade"
    TIMER = "timer"
    FILL = "fill"
    ORDER_ACCEPTED = "order_accepted"
    ORDER_CANCELLED = "order_cancelled"
    CUSTOM = "custom"


PayloadT = TypeVar("PayloadT")


@dataclass(frozen=True, slots=True)
class Event(Generic[PayloadT]):
    ts_ns: int
    type: EventType | str
    payload: PayloadT

    symbol: str | None = None
    source: str | None = None
    seq: int | None = None

    # Escape hatch for venue/feed/backtest-specific metadata.
    meta: Mapping[str, Any] | None = None
```

Then payloads are explicit typed records.

Strategy API:

```python
class Strategy:
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.next_order_id = 1

    def on_start(self, state: MarketStateView) -> None:
        pass

    def on_event(
        self,
        event: Event[Any],
        state: MarketStateView,
    ) -> OrderAction | list[OrderAction] | None:
        return None

    def on_stop(self, state: MarketStateView) -> None:
        pass
```

---

> great. whats the simplest mvp here in this case? im thinking drop generics, use dicts, and then just work with it there until we need the deeper abstraction

Yes. Simplest MVP should be boring and flexible:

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

Strategy API:

```python
class Strategy:
    def on_start(self, state):
        pass

    def on_event(self, event: Event, state):
        return None  # one action, list of actions, or None

    def on_stop(self, state):
        pass
```

Backtester loop:

```python
strategy.on_start(engine.view())

for event in events:
    engine.apply_event(event)

    actions = normalize_actions(strategy.on_event(event, engine.view()))

    for action in actions:
        engine.apply_order_action(action)

strategy.on_stop(engine.view())
```

This is the right MVP because:

- arbitrary event payloads work immediately
- no generic typing friction
- feed-specific adapters can emit plain `Event`
- strategy authors can inspect `event.type` and `event.payload`
- later, hot paths can convert known event types into typed/Cython structs

I’d keep `type`, `ts_ns`, `symbol`, `source`, `seq`, and `payload`. Everything else can go into `meta`.

