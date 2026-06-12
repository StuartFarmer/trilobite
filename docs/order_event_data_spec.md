# Order Event Data Spec

This document defines the initial serialized order-event input for a single-symbol
central limit order book backtest using Lobster-style events.

The matching engine itself does not read files. A loader reads rows, validates and
normalizes them, converts each row into an `OrderType`, and feeds it into the book:

```rust
let event = order_book.execute(order_type);
```

## CSV V1

The first implementation should use a simple CSV file:

```csv
ts,event,order_id,side,price,qty
1000000000,limit,1,bid,10025,10
1000000010,limit,2,ask,10030,5
1000000020,limit,3,bid,10030,2
1000000030,cancel,1,,,
1000000040,market,4,ask,,3
```

### Columns

| Column | Type | Required | Meaning |
| --- | --- | --- | --- |
| `ts` | unsigned 64-bit integer | yes | Event timestamp or monotonic sequence key. Prefer nanoseconds since session start for replayable backtests. |
| `event` | string enum | yes | One of `limit`, `market`, or `cancel`. |
| `order_id` | unsigned 64-bit integer | yes | External order ID. For `cancel`, this is the resting order to cancel. |
| `side` | string enum | limit/market only | `bid` for buy, `ask` for sell. Empty for `cancel`. |
| `price` | unsigned 64-bit integer | limit only | Integer tick price. Empty for `market` and `cancel`. |
| `qty` | unsigned 64-bit integer | limit/market only | Integer quantity in base lots/units. Empty for `cancel`. |

### Normalization Rules

Prices and quantities must be converted to integers before entering the matching
engine. Do not use floating point prices inside the book.

Examples:

```text
$100.25 with cent ticks -> 10025
futures price 5025.25 with 0.25 tick -> 20101 ticks
1.5 shares with 1e-6 share precision -> 1500000 units
```

The file is single-symbol by design. If multi-symbol replay is needed later, add a
`symbol` column and route each symbol to its own book.

### CSV To Lobster Mapping

```text
event=limit:
  OrderType::Limit { id: order_id, side, price, qty }

event=market:
  OrderType::Market { id: order_id, side, qty }

event=cancel:
  OrderType::Cancel { id: order_id }
```

The replay driver should process rows in ascending `ts` order. If two rows share
the same `ts`, file order is the tie-breaker.

## Binary Packed V1

After the CSV loop works, the compact file format should be a stream of fixed-size
records. The binary format is little-endian and contains no per-row delimiters.

The initial row type intentionally uses `uint64_t` order IDs even though Lobster
supports `u128` IDs. That keeps the file portable across C/C++/Rust readers without
compiler-specific 128-bit integer layout assumptions. The loader can cast the
`uint64_t` ID to Lobster's `u128`.

```c
#include <stdint.h>

#define LOB_EVENT_LIMIT  1u
#define LOB_EVENT_MARKET 2u
#define LOB_EVENT_CANCEL 3u

#define LOB_SIDE_BID  0u
#define LOB_SIDE_ASK  1u
#define LOB_SIDE_NONE 255u

typedef struct __attribute__((packed)) LobEventRowV1 {
  uint64_t ts;
  uint64_t order_id;
  uint64_t price;
  uint64_t qty;
  uint8_t event_type;
  uint8_t side;
  uint16_t flags;
  uint32_t reserved;
} LobEventRowV1;
```

Record size: 40 bytes.

### Binary Field Semantics

| Field | Type | Meaning |
| --- | --- | --- |
| `ts` | `uint64_t` | Timestamp or monotonic sequence key. |
| `order_id` | `uint64_t` | External order ID. For cancel, this is the order to cancel. |
| `price` | `uint64_t` | Integer tick price. Set to `0` for market/cancel. |
| `qty` | `uint64_t` | Integer quantity. Set to `0` for cancel. |
| `event_type` | `uint8_t` | `1=limit`, `2=market`, `3=cancel`. |
| `side` | `uint8_t` | `0=bid`, `1=ask`, `255=none`. Use `255` for cancel. |
| `flags` | `uint16_t` | Reserved for later behavior such as post-only, reduce-only, or strategy tags. Must be `0` in v1. |
| `reserved` | `uint32_t` | Reserved for future expansion. Must be `0` in v1. |

### Binary Validation Rules

For `LOB_EVENT_LIMIT`:

```text
side must be bid or ask
price must be > 0
qty must be > 0
```

For `LOB_EVENT_MARKET`:

```text
side must be bid or ask
price must be 0
qty must be > 0
```

For `LOB_EVENT_CANCEL`:

```text
side must be none
price must be 0
qty must be 0
```

For all rows:

```text
flags must be 0
reserved must be 0
rows should be replayed in file order after any required timestamp sorting
```

## Loader Responsibilities

The loader owns file parsing and validation. The order book owns only matching.

The loader should:

1. Read CSV rows or fixed-size binary rows.
2. Validate enum values and required fields.
3. Ensure prices and quantities are integer normalized.
4. Convert row IDs to Lobster IDs.
5. Convert row events to `OrderType`.
6. Feed each event to `OrderBook::execute`.
7. Send returned `OrderEvent` values to portfolio, fee, PnL, and metrics logic.

## Fee Model Hook

Fees should be applied from fills, not from submitted order type alone. A market
order is always a taker, but a limit order can also take liquidity if it crosses
the opposite best quote.

Lobster's `FillMetadata` identifies the roles:

```text
order_1 = taker order
order_2 = maker/resting order
price = maker price
qty = filled quantity
taker_side = side of the taker
```

That means the backtester can apply taker fees to `order_1` and maker fees or
rebates to `order_2`.

## Later Extensions

Keep CSV V1 and Binary V1 small until the full replay loop is working. Likely
future extensions:

```text
reduce quantity while preserving queue priority
replace/cancel-and-new while losing queue priority
post-only limit orders
time-in-force
strategy_id or account_id
symbol routing for multi-symbol backtests
binary file header with magic/version/schema metadata
```
