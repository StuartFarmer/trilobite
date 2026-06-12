# Lobster Repo Analysis

This note summarizes the local analysis of the `rubik/lobster` repository cloned
under `.external/lobster`. The clone is for reference only and is ignored by this
repo's local Git exclude rules.

## Repo Shape

The Lobster repository has two relevant parts:

```text
.external/lobster/src/
.external/lobster/quantcup/
```

`src/` contains Lobster's Rust limit order book implementation.

`quantcup/` contains the QuantCup C matching-engine API and harness, including:

```text
engine.h
types.h
limits.h
engine.c
_engine.c
double_link_list.c
test.c
score.c
score_feed.h
```

Our local `engine.c` is functionally the same as
`.external/lobster/quantcup/engine.c`. The differences are comments and
formatting.

## QuantCup C Engine

The QuantCup C engine is a contest-style matching kernel. Its public API is:

```c
void init();
void destroy();
t_orderid limit(t_order order);
void cancel(t_orderid orderid);
void execution(t_execution exec);
```

`execution` is a callback supplied by the host.

The basic types are:

```c
typedef unsigned long t_orderid;
typedef unsigned short t_price;
typedef unsigned long t_size;
typedef int t_side;
```

Side convention:

```text
Bid = 0
Ask = 1
```

Order shape:

```c
typedef struct {
  char symbol[STRINGLEN];
  char trader[STRINGLEN];
  t_side side;
  t_price price;
  t_size size;
} t_order;
```

Execution reports reuse the same shape:

```c
typedef t_order t_execution;
```

QuantCup prices are fixed-point integer prices:

```text
123.45 -> 12345
```

The QuantCup `limits.h` defines:

```text
MAX_PRICE = 65536
MIN_PRICE = 1
STRINGLEN = 5
```

### C Engine Design

The optimized QuantCup implementation uses:

```text
pricePoints[MAX_PRICE + 1]
```

Each `pricePoints[price]` entry contains a FIFO linked list of resting orders at
that price. The engine tracks:

```text
askMin = current lowest ask price
bidMax = current highest bid price
```

Incoming buys scan asks upward from `askMin`. Incoming sells scan bids downward
from `bidMax`.

Orders are stored in a static arena:

```text
arenaBookEntries[MAX_NUM_ORDERS]
```

Cancellation is lazy: `cancel(orderid)` sets the arena entry's size to zero. The
node remains in the linked list and is skipped during later matching.

### C Engine Limitations

The QuantCup engine is useful as a performance reference, but it is not a full
backtesting exchange simulator.

Important limitations:

```text
generated internal order IDs only
single global book
no market order type
no external order IDs
no direct fill return value
callback-only execution reporting
no depth or book snapshot API
static price range
static max order capacity
lazy cancel can leave stale best bid/ask cursors
trade price is incoming limit price, not resting maker price
```

The last point matters for realistic backtesting. Actual markets generally fill
at the resting maker order's price.

## Lobster Rust Engine

Lobster's Rust implementation is more suitable as the starting point for our
backtesting loop.

The public crate exports:

```rust
OrderBook
OrderType
OrderEvent
Side
FillMetadata
BookDepth
BookLevel
Trade
```

The main public entrypoint is:

```rust
let event = order_book.execute(order_type);
```

## Input Shape

Lobster accepts in-memory `OrderType` values:

```rust
pub enum OrderType {
    Market {
        id: u128,
        side: Side,
        qty: u64,
    },
    Limit {
        id: u128,
        side: Side,
        qty: u64,
        price: u64,
    },
    Cancel {
        id: u128,
    },
}
```

Side is:

```rust
pub enum Side {
    Bid,
    Ask,
}
```

Lobster only accepts integer prices and quantities. The backtest loader must
convert real prices and real quantities into integer ticks and lots before
constructing `OrderType`.

For our first serialized input format, rows map to Lobster as:

```text
event=limit:
  OrderType::Limit { id: order_id, side, price, qty }

event=market:
  OrderType::Market { id: order_id, side, qty }

event=cancel:
  OrderType::Cancel { id: order_id }
```

## Output Shape

`OrderBook::execute` returns an `OrderEvent`:

```rust
pub enum OrderEvent {
    Unfilled { id: u128 },
    Placed { id: u128 },
    Canceled { id: u128 },
    PartiallyFilled {
        id: u128,
        filled_qty: u64,
        fills: Vec<FillMetadata>,
    },
    Filled {
        id: u128,
        filled_qty: u64,
        fills: Vec<FillMetadata>,
    },
}
```

Each fill is:

```rust
pub struct FillMetadata {
    pub order_1: u128,
    pub order_2: u128,
    pub qty: u64,
    pub price: u64,
    pub taker_side: Side,
    pub total_fill: bool,
}
```

Role convention:

```text
order_1 = taker order
order_2 = maker/resting order
price = maker/resting price
qty = filled quantity
taker_side = side of the incoming liquidity-taking order
```

This output is enough to drive fills, maker/taker fees, position updates, cash
updates, PnL, and metrics.

## Lobster Internal Design

Lobster's `OrderBook` stores:

```rust
last_trade: Option<Trade>,
traded_volume: u64,
min_ask: Option<u64>,
max_bid: Option<u64>,
asks: BTreeMap<u64, Vec<usize>>,
bids: BTreeMap<u64, Vec<usize>>,
arena: OrderArena,
default_queue_capacity: usize,
track_stats: bool,
```

Unlike QuantCup's dense price array, Lobster uses sparse `BTreeMap`s keyed by
price.

Each price level stores a FIFO queue of arena indices:

```text
price -> Vec<arena_index>
```

Order data lives in an arena:

```rust
orders: Vec<LimitOrder>
free: Vec<usize>
order_map: HashMap<u128, usize>
```

This gives Lobster:

```text
external u128 order IDs
reusable arena slots
dynamic growth if the preallocated arena fills
sparse price levels
explicit cancel support
```

## Matching Flow

The high-level flow is:

```text
OrderBook::execute
  -> _execute
    -> market / limit / cancel
```

Market orders:

```text
Bid market -> match_with_asks
Ask market -> match_with_bids
```

Limit orders:

```text
Bid limit -> match_with_asks up to limit price
Ask limit -> match_with_bids down to limit price
```

If a limit order still has remaining quantity after immediate matching, the
remainder rests on the book at its limit price.

The actual price-level matching happens in `process_queue`. It walks the FIFO
queue at a price level, fills against resting orders in order, reduces maker
quantity, drains fully filled maker orders, and emits `FillMetadata`.

## Maker-Price Fills

Lobster fills at the resting maker order's price.

Example:

```text
Book:
Ask 100 x 10

Incoming:
Buy limit 105 x 3

Fill:
3 @ 100
```

The incoming buyer is willing to pay up to 105, but the resting seller is already
offering at 100. The trade prints at 100.

This is the right behavior for our backtesting model.

## Maker/Taker Fees

Fees should be derived from fill roles, not from submitted order type alone.

A market order is always a taker. A limit order can also be a taker if it is
marketable when submitted.

Crossing logic:

```text
Buy limit takes if buy price >= best ask
Sell limit takes if sell price <= best bid
```

Do not use "crossing the mid" as the fee criterion. Mid price is only:

```text
(best_bid + best_ask) / 2
```

A limit can cross the mid without touching the opposite quote if the spread is
wide.

Lobster identifies roles in `FillMetadata`:

```text
order_1 -> taker fee
order_2 -> maker fee or rebate
```

## Backtesting Loop

For the first single-symbol backtesting loop, Lobster should sit at the center:

```text
serialized event file
  -> parse rows
  -> validate fields
  -> normalize prices and quantities to integers
  -> construct OrderType
  -> OrderBook::execute
  -> process OrderEvent
  -> apply fills, fees, positions, cash, PnL, metrics
```

The order book should only handle matching. The surrounding backtester owns:

```text
file parsing
timestamp ordering
symbol metadata
strategy/account ownership
fee model
portfolio state
cash accounting
PnL
metrics
reporting
```

## Serialized Data Relationship

The planned CSV event format is:

```csv
ts,event,order_id,side,price,qty
1000000000,limit,1,bid,10025,10
1000000010,limit,2,ask,10030,5
1000000020,limit,3,bid,10030,2
1000000030,cancel,1,,,
1000000040,market,4,ask,,3
```

These rows are not Lobster-native. A loader converts them into `OrderType`.

The companion symbol definition explains how to interpret integer event prices
and quantities:

```text
stored price -> real price
stored qty -> real quantity
contract multiplier -> notional/PnL
fee schedule -> maker/taker costs
```

## Modify / Replace

Initial implementation can use Lobster as-is:

```text
limit
market
cancel
```

Replace can initially be modeled as:

```text
cancel old order
submit new limit order
```

This loses queue priority, which is the safest default.

Later, add a dedicated reduce operation:

```text
Reduce { id, new_qty }
```

Reducing quantity should preserve queue priority. Changing price, increasing
quantity, or changing side should be treated as cancel-and-new unless a target
venue's rules say otherwise.

## Recommendation

Use Lobster as the functional reference and likely starting point for the
single-symbol CLOB simulator.

Use QuantCup as a performance reference only.

The likely path:

```text
1. Build CSV replay into Lobster.
2. Add portfolio, fee, and PnL handling from OrderEvent fills.
3. Add symbol metadata manually, then formalize the symbol file.
4. Add compact binary event rows.
5. Add reduce/replace semantics.
6. Optimize the book structure only after the full loop works.
```
