Timestamp: 2026-06-13 11:19:28 CEST

Topic title: Extensible HFT Backtest Event ABI

Summary:
We decomposed a flexible ABI for HFT and market-making strategy backtests. The core direction is a single `on_event` strategy entrypoint, a fixed canonical event header, required event types for simulation, and freely extensible custom payload schemas. Feeds are assumed to live outside this codebase and emit already encoded events. Backtests can serialize feed logs, merge them deterministically by timestamp and sequence, and dispatch events to strategies. Cap'n Proto is a plausible schema and storage format, especially as a fixed binary header plus Cap'n Proto payload.

Key details:

* The current Python strategy ABI is `strategy.on_event(event, book) -> OrderAction | None`.
* For the new ABI, the engine should guarantee ordered delivery and action simulation, while strategies own dispatch and feature state.
* Required simulation event types should cover book state, trades, order lifecycle, fills, positions, timers, and stream control.
* Custom strategy events should be freely extensible through `event_type`, `schema_id`, and opaque or typed payloads.
* For v1, use one `on_event`; strategies dispatch internally on `(event_type, source_id, instrument_id)` or `(schema_id, source_id, instrument_id)`.
* Cap'n Proto can define event payload schemas and serialization, but the runtime strategy ABI should remain a small header-plus-payload interface.

Follow-ups:

* Draft concrete `EventHeader` fields and integer enum ranges.
* Define required canonical schemas: `BookDelta`, `BookSnapshot`, `Trade`, `OrderUpdate`, `Fill`, `Timer`, `TradingStatus`.
* Decide whether the first implementation stores payloads as raw bytes, Python decoded objects, or typed Cython memoryviews.
* Prototype a simple fixed-header plus payload log file and multi-log merge.

## Canonical Conversation Reference

> we need to come up with a General strategy ABI in Cython. so first tell me what the ABI is in Python and what all of the state is that we have available at each event

*In Python, this is not really a binary ABI yet. It is a strategy object protocol:*

```python
strategy.on_event(event: MarketEvent, book: MarketReplayBook) -> OrderAction | None
```

The event order is:

1. Apply the public market event to the book.
2. Call `strategy.on_event(event, book)`.
3. If the strategy returns an action, append it and apply it immediately.
4. Append any fills from the market event or from the action.

So at `on_event`, the strategy sees the post-market-event book, but before its own new action is applied.

### Python Event ABI

`MarketEvent` is either:

`BookLevelEvent`:

* `ts_ns`
* `side`
* `price`
* `qty`
* `action`: `SET` or `DELETE`
* `seq`

`TradeEvent`:

* `ts_ns`
* `taker_side`
* `price`
* `qty`
* `trade_id`
* `seq`

### Python Action ABI

The strategy may return one action or `None`.

Currently defined actions:

* `LimitOrderAction(ts_ns, order_id, side, price, qty)`
* `MarketOrderAction(ts_ns, order_id, side, qty)`
* `CancelOrderAction(ts_ns, order_id)`

But replay currently applies only limit and market actions; cancel is defined but not implemented in `_apply_order_action`.

### Book State Available To Strategy

Public-ish methods on `MarketReplayBook`:

* `book.best_bid() -> int | None`
* `book.best_ask() -> int | None`
* `book.level(side, price) -> PriceLevelQueue | None`
* `book.snapshot(side, price) -> tuple[...]`

At a specific level, the state can include:

* visible market quantity
* our resting quantity
* total quantity
* FIFO queue chunks via snapshot: `("market", qty, None)` or `("us", qty, order_id)`

Technically, a Python strategy can also reach internals like `book._bids`, `book._asks`, `BookLevelState.market_qty`, `BookLevelState.queue`, and queue chunks. I would not treat those as ABI unless we intentionally bless them.

### State Not Passed To Strategy

Important absences:

* fills from the just-applied market event are not passed to `on_event`
* current position, cash, PnL, fees, latency, order status, and portfolio state do not exist yet
* prior events/history are not provided unless the strategy stores them itself
* all-level book iteration is not exposed by public API
* only one action can be returned per event

### Existing Cython Shape

There are two Cython surfaces already:

Compatibility path:

```python
cpdef object on_event(self, object event, object book)
```

This mirrors Python and returns Python action objects. It still crosses the Python/Cython boundary every event.

Typed path:

Market rows are columnar `array("q")` buffers:

* `ts_ns`
* `kind`: `KIND_BOOK`, `KIND_TRADE`, `KIND_BOOK_DELETE`
* `side`: bid/ask encoding; for trades, this is taker side
* `price`
* `qty`

Actions are also primitive columns:

* `ts_ns`
* `kind`
* `order_id`
* `side`
* `price`
* `qty`

Fills:

* `ts_ns`
* `order_id`
* `side`
* `price`
* `qty`
* `maker`

For a general Cython strategy ABI, the real decision is whether strategies get a Python-like `book` object, or a typed context containing only blessed state: event row, top of book, selected level state, own-order state, recent fills, and an action writer. Current Python gives more freedom, but the typed ABI needs to be explicit because several useful pieces of state are not currently formalized.

---

> given that this is to develop and backtest hft / market making strategies, what are all of the core data that we need to construct any type of online / live features from the market?
>
> ie: fills, trades, add/removes, etc.
>
> and then a strategy can subscribe to certain events (just like we would subscribe to websockets from the exchange or fix messages) to do what it needs to do to update its own state and create an action

For HFT / market making, the core ABI should look less like "strategy gets a book object" and more like a live exchange feed:

```text
ordered event stream -> shared market/account state -> strategy subscriptions -> emitted actions
```

The strategy should subscribe to the event classes it needs, update its own feature state online, and emit actions.

### Core Event Data

The minimum useful event universe is:

| Class | Events | Why It Matters |
|---|---|---|
| Market book | `book_add`, `book_modify`, `book_delete`, `book_clear`, `snapshot` | Reconstruct L2/L3 book, depth, queue estimates, imbalance, OFI |
| Quotes / BBO | `best_bid`, `best_ask`, `quote_update` | Fast top-of-book strategies without full-depth subscription |
| Trades | `trade` | Aggressor flow, short-term alpha, toxicity, realized spread |
| Auctions / session | `halt`, `resume`, `auction_start`, `auction_end`, `trading_status` | Avoid quoting during invalid regimes |
| Reference data | `instrument`, `tick_size`, `lot_size`, `fees`, `session_config` | Normalize prices, sizes, fees, risk limits |
| Own order lifecycle | `order_ack`, `order_reject`, `order_cancel_ack`, `order_replace_ack`, `order_expire` | Know what is actually live |
| Own fills | `fill`, `partial_fill`, `trade_bust/correction` | Inventory, realized PnL, queue model calibration |
| Risk/account | `position_update`, `balance_update`, `margin_update` | Inventory and risk-aware quoting |
| Clock/control | `timer`, `heartbeat`, `watermark`, `end_of_stream` | Time-based features, stale data detection, deterministic replay |

For market making, the most important split is:

```text
public market events:
  book deltas, trades, trading status

private strategy/account events:
  order acks, rejects, cancels, replaces, fills, positions

control events:
  timers, heartbeats, snapshots, stream resets
```

### Fields Every Event Should Carry

Every event should have a small common header:

```text
ts_exchange_ns
ts_receive_ns
seq
venue_id
symbol_id
event_type
```

Then event-specific payload.

For book deltas:

```text
side
price_ticks
qty
order_id?        # only if L3 / order-level data
level?           # optional if venue sends level-indexed data
delta_or_set     # add/remove/modify/set/delete
```

For trades:

```text
trade_id
price_ticks
qty
aggressor_side
maker_order_id?  # if known
taker_order_id?  # if known
```

For own order updates:

```text
client_order_id
exchange_order_id
side
price_ticks
qty
remaining_qty
status
reason
```

For fills:

```text
client_order_id
exchange_order_id
fill_id
side
price_ticks
qty
liquidity_flag   # maker/taker
fee
position_after?  # optional but useful
```

### State Needed To Build Online Features

A strategy can construct almost any online feature if the engine maintains or exposes these state surfaces:

```text
market state:
  current book
  best bid / ask
  depth by level
  recent trades
  trade direction / signed flow
  spread
  midprice
  microprice
  imbalance
  order-flow imbalance
  volatility / returns windows
  event rates

own state:
  live orders
  pending orders
  queue position estimates
  fills
  inventory
  cash / realized PnL
  unrealized PnL
  fees
  risk limits

clock state:
  current exchange time
  current receive/sim time
  time since last book update
  time since last trade
  time since last fill
  time since last order action
```

The raw ABI should avoid baking in features like imbalance or microprice. Those should be strategy-side or reusable feature modules. The ABI should provide the sufficient raw facts to compute them online.

### Subscription Model

A clean strategy shape would be:

```python
class Strategy:
    subscriptions = {
        "book_delta": ["BTC-USD"],
        "trade": ["BTC-USD"],
        "fill": ["BTC-USD"],
        "order_update": ["BTC-USD"],
        "timer": "10ms",
    }

    def on_book_delta(self, event, ctx): ...
    def on_trade(self, event, ctx): ...
    def on_fill(self, event, ctx): ...
    def on_order_update(self, event, ctx): ...
    def on_timer(self, event, ctx): ...
```

Where `ctx` gives controlled access to:

```text
ctx.book
ctx.orders
ctx.position
ctx.risk
ctx.clock
ctx.actions
```

The strategy emits actions through an action writer, not by mutating engine state directly:

```text
new_limit_order
cancel_order
replace_order
market_order
cancel_all
set_quote
```

For market making, `set_quote` can be a higher-level convenience, but the core ABI should still support primitive order actions.

### Key Design Point

The backtester should replay the same logical streams a live system would receive:

```text
market data feed
private order/execution feed
timers
```

Then the strategy does not care whether it is in backtest or live mode. It only sees subscribed events in deterministic order and emits actions. That is the right foundation for a Cython ABI too: compact typed event rows in, compact typed action rows out, with explicit state/query surfaces instead of arbitrary Python object access.

---

> the abi should be broad enough to be flexible to our changing needs. for example, i have a strategy that injests data from spot and futures and makes trades on both. so, the events would be custom to my needs along with the data feeds.
>
> so lets first decompose what an event is / feed and how it could be configured and developed to be extendable easily with cython extensions or python classes

Start with this split:

```text
Event = one immutable fact that happened.
Feed = an ordered source of events with schema, timing, identity, and replay rules.
Strategy = subscriber that receives selected event types and emits actions.
```

The ABI should not hard-code "book/trade/fill" as the universe. Those are default schemas. The system should allow user-defined feeds and event types, including spot/futures cross-market data.

### Event

Every event should have a small universal envelope plus a typed payload.

```text
EventEnvelope:
  event_type_id        # trade, book_delta, fill, custom_basis_signal, etc.
  schema_id            # exact payload layout/version
  feed_id              # where this came from
  venue_id             # Binance, CME, Coinbase, etc.
  instrument_id        # BTC spot, BTC perpetual, ES future, etc.
  account_id           # optional/private feed ownership
  seq                  # feed-local sequence
  ts_event_ns          # exchange/source timestamp
  ts_recv_ns           # local/backtest receive timestamp
  flags                # snapshot, delta, correction, replayed, stale, etc.
```

Payload is event-specific:

```text
TradePayload:
  price
  qty
  aggressor_side
  trade_id

BookDeltaPayload:
  side
  price
  qty
  action     # add/set/remove/delete
  order_id?  # if L3

FillPayload:
  order_id
  price
  qty
  liquidity
  fee
```

A custom strategy could define:

```text
FundingRatePayload:
  funding_rate
  next_funding_ts
  mark_price

SpotFutureBasisPayload:
  spot_mid
  future_mid
  basis
  annualized_basis
```

The envelope gives routing, ordering, and identity. The payload gives meaning.

### Feed

A feed is not just "a list of events." It needs configuration:

```text
FeedConfig:
  feed_id
  name
  source_kind          # live_ws, fix, file, synthetic, python_generator
  venue_id
  symbols/instruments
  event_schemas        # event types this feed can emit
  ordering_key         # seq, ts_recv_ns, composite
  snapshot_policy      # required, optional, periodic, none
  heartbeat_policy
  recovery_policy      # gap handling, resync behavior
  decoder              # Python or Cython extension
  normalizer           # optional exchange-native -> canonical conversion
```

For a spot/futures example:

```text
feeds:
  binance_spot_md:
    event_schemas: [book_delta, trade]
    instruments: [BTCUSDT_SPOT]

  binance_perp_md:
    event_schemas: [book_delta, trade, funding_rate, mark_price]
    instruments: [BTCUSDT_PERP]

  private_orders:
    event_schemas: [order_update, fill]
    instruments: [BTCUSDT_SPOT, BTCUSDT_PERP]
```

Then the strategy subscribes to exactly what it needs.

### Subscription

A strategy should be declarative about subscriptions:

```python
subscriptions = [
    Subscribe(feed="binance_spot_md", event="book_delta", instrument="BTCUSDT_SPOT"),
    Subscribe(feed="binance_perp_md", event="book_delta", instrument="BTCUSDT_PERP"),
    Subscribe(feed="binance_perp_md", event="funding_rate", instrument="BTCUSDT_PERP"),
    Subscribe(feed="private_orders", event="fill", instrument="*"),
    Subscribe(timer="10ms"),
]
```

Handlers can be generic or typed:

```python
def on_event(self, event, ctx):
    ...

def on_book_delta(self, event, ctx):
    ...

def on_fill(self, event, ctx):
    ...

def on_custom_basis_signal(self, event, ctx):
    ...
```

For Cython, the same model should compile down to typed handlers:

```cython
cdef void on_book_delta(self, EventHeader* h, BookDeltaPayload* p, StrategyContext* ctx)
cdef void on_funding_rate(self, EventHeader* h, FundingRatePayload* p, StrategyContext* ctx)
```

### Python vs Cython Development Path

I would make the ABI two-layered.

Python authoring layer:

```python
@dataclass(slots=True, frozen=True)
class Event:
    envelope: EventEnvelope
    payload: object
```

Good for flexibility, research, debugging, and custom feeds.

Cython hot path:

```text
homogeneous typed batches:
  header columns
  payload columns
```

Instead of one giant union for every possible event, use one typed batch per schema:

```text
BookDeltaBatch:
  ts_event_ns[:]
  ts_recv_ns[:]
  feed_id[:]
  instrument_id[:]
  seq[:]
  side[:]
  price[:]
  qty[:]
  action[:]

FundingRateBatch:
  ts_event_ns[:]
  instrument_id[:]
  funding_rate[:]
  next_funding_ts[:]
```

That keeps Cython fast and still extensible. New event types are added by registering a new schema and optionally generating a Cython payload struct/batch.

### Extensibility Mechanism

The key abstraction is a schema registry:

```text
EventSchema:
  name
  version
  event_type_id
  fields:
    - name
    - type          # int64, float64, bool, enum, string_id, bytes_ref
    - required
    - semantic unit # ticks, lots, ns, bps, currency
```

From this schema, we can support:

```text
Python dataclass event
Cython cdef struct
columnar batch arrays
file serialization
validation
strategy handler signature
```

This lets user-defined events exist without changing the engine core.

### Important Design Rule

The engine should only require the envelope. Payload schemas are pluggable.

Core engine responsibilities:

```text
decode feeds
timestamp/order events
route events to subscribers
maintain optional shared state stores
collect actions
simulate/live-route actions
record replay output
```

Strategy responsibilities:

```text
subscribe to feeds/events
maintain custom feature state
query shared state when useful
emit actions
```

So the ABI becomes broad because it standardizes event identity, routing, timing, and schema registration, not because it tries to predict every event type in advance.

---

> "Feed = an ordered source of events with schema, timing, identity, and replay rules." assume a feed is implemented outside of this codebase and it just provides the already properly encoded events in the structure we desire.
>
> thus, we can serialize and save feed logs and then run them all together in a single backtest.
>
> so a packed data structure could be:
>
> ts, event_type, <struct of the event which the strategy will take care of>
>
> thus there are a few canonical event_types that are REQUIRED to simulate the backtest, but we can freely extend it however we'd like

Yes. If feeds are external and already emit encoded events, then the simulator ABI can be much smaller:

```text
packed event log(s) -> global time merge -> dispatch -> strategy/action simulator
```

The core does not need to know every event payload. It only needs to know enough to order, route, and simulate required exchange/account mechanics.

### Packed Event Shape

I would not use only:

```text
ts, event_type, payload
```

I would use a fixed header:

```text
EventHeader:
  ts_ns: int64
  event_type: uint16
  schema_id: uint16
  source_id: uint16
  instrument_id: uint32
  seq: uint64
  payload_len: uint32
  flags: uint32
```

Then:

```text
payload: bytes[payload_len]
```

For hot Cython paths, homogeneous event batches can expose payloads as typed memoryviews. For generic replay, the payload can remain opaque and be passed to the strategy's registered decoder/handler.

`event_type` answers "what category is this?"

`schema_id` answers "what exact struct layout/version is this?"

`source_id` lets you distinguish spot feed, futures feed, private feed, synthetic signal feed, etc.

`instrument_id` lets one strategy trade multiple symbols/venues.

`seq` gives deterministic tie-breaking and gap checking.

`payload_len` makes unknown/custom payloads skippable.

### Required Canonical Event Types

To simulate a backtest, only a few event types must be canonical because the engine must understand them.

I would split them into three groups.

#### 1. Market Simulation Events

Required if we simulate orders against market data:

```text
BOOK_SNAPSHOT
BOOK_DELTA
TRADE
TRADING_STATUS
```

`BOOK_SNAPSHOT` initializes or resets book state.

`BOOK_DELTA` updates visible depth or L3 order state.

`TRADE` consumes liquidity and can trigger maker fills.

`TRADING_STATUS` handles open/closed/halted/auction/stale regimes.

If the backtester is not simulating queue/fills and only replays signals, then even these can be strategy-only. But for realistic market making, the simulator needs at least book and trade semantics.

#### 2. Private/Account Events

Required to model strategy state and action outcomes:

```text
ORDER_ACK
ORDER_REJECT
ORDER_CANCEL_ACK
ORDER_REPLACE_ACK
ORDER_EXPIRE
FILL
POSITION
BALANCE
```

In pure backtest mode, these may be generated by the simulator after strategy actions.

In live/replay mode, they may come from a private feed log.

For backtesting, the canonical distinction matters:

```text
public feed events:
  what the market did

private simulated events:
  what happened to our orders

custom strategy events:
  anything strategy-specific
```

#### 3. Control Events

Required for deterministic replay:

```text
TIMER
HEARTBEAT
STREAM_RESET
END_OF_STREAM
```

`TIMER` is important because many market making strategies need time-based cancellation, requoting, stale quote checks, and periodic risk updates even when no market event arrives.

### Freely Extensible Event Types

Everything else can be custom:

```text
FUNDING_RATE
MARK_PRICE
INDEX_PRICE
OPEN_INTEREST
LIQUIDATION
VOL_SURFACE
NEWS_SIGNAL
PREDICTION
SPOT_FUTURE_BASIS
CUSTOM_FEATURE_VECTOR
```

The engine does not need to decode these. It only routes them to strategies that subscribed to their `event_type/schema_id`.

### Canonical Payloads

For canonical simulation, payload structs should be fixed and boring.

Example:

```text
BookDeltaPayload:
  side: uint8
  action: uint8        # add/set/modify/delete
  price: int64         # ticks
  qty: int64           # lots/base units
  order_id: uint64     # 0 for L2

TradePayload:
  price: int64
  qty: int64
  aggressor_side: uint8
  trade_id: uint64

FillPayload:
  order_id: uint64
  price: int64
  qty: int64
  liquidity: uint8     # maker/taker
  fee: int64
```

For custom events, users define their own payload structs.

### Backtest Merge

Multiple feed logs become one deterministic stream:

```text
sort key:
  ts_ns
  source_priority
  seq
  file_index
```

That lets you replay spot, futures, private events, timers, and synthetic signals together.

Example:

```text
spot_book.log
spot_trades.log
perp_book.log
perp_funding.log
private_orders.log
timers.log
```

All of these contain the same fixed event header. Payloads vary by schema.

### Strategy ABI

The strategy subscribes by event type/schema/source/instrument:

```text
subscribe(event_type=BOOK_DELTA, source=spot, instrument=BTC_SPOT)
subscribe(event_type=BOOK_DELTA, source=perp, instrument=BTC_PERP)
subscribe(event_type=FUNDING_RATE, source=perp, instrument=BTC_PERP)
subscribe(event_type=FILL, source=sim_private, instrument=*)
subscribe(event_type=TIMER, interval=10ms)
```

Then handlers can be:

```python
def on_event(self, header, payload, ctx):
    ...

def on_book_delta(self, header, book_delta, ctx):
    ...

def on_custom(self, header, raw_payload, ctx):
    ...
```

For Cython:

```cython
cdef void on_book_delta(
    self,
    EventHeader* h,
    BookDeltaPayload* p,
    StrategyContext* ctx,
)

cdef void on_custom_event(
    self,
    EventHeader* h,
    const unsigned char* payload,
    uint32_t payload_len,
    StrategyContext* ctx,
)
```

### Core Principle

The simulator must understand only the event types needed to produce realistic order/fill/account state.

The strategy can understand everything else.

So the ABI should be:

```text
fixed event header
canonical simulation event schemas
custom schema registry
opaque/custom payload routing
typed Cython fast path for known schemas
```

---

> subscribe(event_type=BOOK_DELTA, source=spot, instrument=BTC_SPOT)
> subscribe(event_type=BOOK_DELTA, source=perp, instrument=BTC_PERP)
> subscribe(event_type=FUNDING_RATE, source=perp, instrument=BTC_PERP)
> subscribe(event_type=FILL, source=sim_private, instrument=*)
> subscribe(event_type=TIMER, interval=10ms)
>
> but there would be two different events here, one for the spot book delta and one for the perp book delta.
>
> the best way i see, at the start, is to have a single 'on_event' which then would be a general dispatch function to the actual handler

Yes. At the start, I would use one required strategy entrypoint:

```python
def on_event(self, event, ctx) -> None:
    ...
```

Then the strategy owns dispatch:

```python
def on_event(self, event, ctx):
    if event.event_type == BOOK_DELTA:
        if event.source_id == SPOT_FEED:
            self.on_spot_book_delta(event, ctx)
        elif event.source_id == PERP_FEED:
            self.on_perp_book_delta(event, ctx)

    elif event.event_type == FUNDING_RATE:
        self.on_funding_rate(event, ctx)

    elif event.event_type == FILL:
        self.on_fill(event, ctx)

    elif event.event_type == TIMER:
        self.on_timer(event, ctx)
```

That is the right primitive ABI because it is maximally flexible. The engine only guarantees ordered delivery of events. The strategy decides what each event means.

The key refinement is that `BOOK_DELTA` is the schema/type, while spot/perp are routing identity. So these are not two different event types:

```text
BOOK_DELTA from spot BTC
BOOK_DELTA from perp BTC
```

They are the same event schema with different metadata:

```text
event_type = BOOK_DELTA
source_id = BINANCE_SPOT
instrument_id = BTCUSDT_SPOT

event_type = BOOK_DELTA
source_id = BINANCE_PERP
instrument_id = BTCUSDT_PERP
```

The strategy can still treat them as totally different logical events by dispatching on `(event_type, source_id, instrument_id)`.

A useful ABI shape is:

```text
EventHeader:
  ts_ns
  event_type
  schema_id
  source_id
  instrument_id
  seq
  flags

Event:
  header
  payload
```

Then the dispatch key is usually:

```text
(event_type, source_id, instrument_id)
```

or, if schema versions matter:

```text
(schema_id, source_id, instrument_id)
```

For Python:

```python
class Strategy:
    def on_event(self, event, ctx):
        handler = self.handlers.get(
            (event.event_type, event.source_id, event.instrument_id)
        )
        if handler is not None:
            handler(event, ctx)
```

For Cython, same idea but without dynamic Python dictionaries in the hot path:

```cython
cdef void on_event(self, EventHeader* h, void* payload, StrategyContext* ctx):
    if h.event_type == BOOK_DELTA:
        if h.source_id == SPOT_FEED:
            self.on_spot_book_delta(h, <BookDeltaPayload*>payload, ctx)
        elif h.source_id == PERP_FEED:
            self.on_perp_book_delta(h, <BookDeltaPayload*>payload, ctx)
    elif h.event_type == FUNDING_RATE:
        self.on_funding_rate(h, <FundingRatePayload*>payload, ctx)
```

This gives us the right progression:

```text
v1:
  one on_event
  strategy-owned dispatch
  canonical header
  payload can be Python object or raw packed struct

v2:
  optional helper dispatcher / subscription filtering
  typed payload views for canonical events

v3:
  generated Cython dispatch tables for known schemas
```

I would avoid making the engine call `on_spot_book_delta`, `on_perp_book_delta`, etc. directly at first. That bakes strategy-specific naming and routing into the engine. One `on_event` keeps the ABI stable while letting strategies build whatever dispatch layer they want.

---

> v1:
>   one on_event
>   strategy-owned dispatch
>   canonical header
>   payload can be Python object or raw packed struct
>
> looks good. for this part, is it possible to use something like https://capnproto.org/ to define our events and serialization system so that we can create a class and it will be automatically serialized and deserialized?
>
> or something of this flavor. not sure if im making sense

Yes, you're making sense. Cap'n Proto is exactly in this family: define schemas once, then get structured binary serialization/deserialization across languages. It is strongly typed and schema-based, not self-describing, so we would still keep `schema_id` / `event_type` in our event header to know how to interpret payloads. Cap'n Proto also supports random access and avoids a normal encode/decode step once a message is built/read, which is attractive for logs.

The shape I'd use is:

```text
fixed engine header:
  ts_ns
  event_type
  schema_id
  source_id
  instrument_id
  seq
  flags
  payload_len

payload:
  bytes encoded by schema_id
```

Then `schema_id` can point to a Cap'n Proto schema/type.

Example schema flavor:

```capnp
@0xabcdefabcdefabcd;

struct BookDelta {
  side @0 :UInt8;
  action @1 :UInt8;
  priceTicks @2 :Int64;
  qty @3 :Int64;
  orderId @4 :UInt64;
}

struct Trade {
  priceTicks @0 :Int64;
  qty @1 :Int64;
  aggressorSide @2 :UInt8;
  tradeId @3 :UInt64;
}

struct FundingRate {
  rateBps @0 :Float64;
  markPriceTicks @1 :Int64;
  nextFundingTsNs @2 :Int64;
}
```

Then externally implemented feeds can emit:

```text
EventHeader(... event_type=BOOK_DELTA, schema_id=BOOK_DELTA_V1)
CapnProto(BookDelta)
```

or:

```text
EventHeader(... event_type=FUNDING_RATE, schema_id=BINANCE_PERP_FUNDING_V1)
CapnProto(FundingRate)
```

For Python, `pycapnp` can load schema files directly and create/read messages without a separate generated-code step, which is convenient for research and feed development. For Cython/hot-path work, I would be more careful: passing `pycapnp` dynamic objects into every `on_event` may become too slow. The better performance path is:

```text
Cap'n Proto / packed log on disk
-> loader decodes or views payloads
-> normalized typed rows / memoryviews
-> Cython strategy loop
```

So I would not make Cap'n Proto itself the strategy ABI. I'd make it the schema and storage format, then expose a small runtime ABI:

```python
def on_event(self, header, payload, ctx):
    ...
```

Where `payload` can be one of:

```text
Python mode:
  decoded Cap'n Proto reader or Python wrapper

Cython mode:
  raw pointer / typed struct / memoryview decoded from schema_id
```

There are two good implementation options:

1. Whole event as Cap'n Proto
   Simpler, more self-contained. But merging/sorting many logs may require opening every message to read `ts_ns`.

2. Fixed binary header + Cap'n Proto payload
   Better for backtesting. The engine can merge logs by `ts_ns`, `source_id`, `seq` without decoding payloads. Strategies decode only subscribed events.

I'd pick option 2.

One caveat: Cap'n Proto schemas are not dynamic JSON-like blobs. That is a feature here. Custom events are still easy, but they should register a schema:

```text
schema_id -> schema file + type name + version + decoder
```

So the design becomes:

```text
required canonical schemas:
  book_delta
  book_snapshot
  trade
  order_update
  fill
  timer
  trading_status

custom schemas:
  funding_rate
  mark_price
  spot_future_basis
  prediction_vector
  anything user-defined
```

That gives us the flexibility you want without turning the core simulator into a pile of ad hoc Python objects.
