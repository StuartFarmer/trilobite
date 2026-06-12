# Market Replay Simulator POC

This document describes the Python proof of concept for a single-symbol market
replay simulator with synthetic queue position. The goal is not to replace a
real L3/MBO matching engine. The goal is to make our assumptions explicit,
testable, and easy to port into compiled code later.

## Core Idea

The simulator separates two event classes:

```text
market-data events:
  BookLevelEvent
  TradeEvent

strategy order actions:
  LimitOrderAction
  MarketOrderAction
  CancelOrderAction
```

Market-data events come from replay files. Strategy order actions are generated
by our strategy during replay. The current POC implements limit-order actions and
maker fills for resting orders. Market orders and cancel actions are typed, but
not yet executed by the replay loop.

## Replay Loop

The loop is intentionally small:

```python
for event in market_events:
    fills += book.apply_market_event(event)
    action = strategy.on_event(event, book)
    if action is not None:
        fills += book.apply_order_action(action)
```

The ordering matters. The market event is applied first, then the strategy sees
the updated book and may respond. That keeps the POC causal and matches the
event-driven backtesting shape we want.

## Event Shapes

`BookLevelEvent` is an L2 visible-depth update:

```text
ts_ns: integer nanoseconds
side: bid or ask
price: integer tick price
qty: integer visible quantity
action: set or delete
seq: optional venue sequence
```

`TradeEvent` is a public trade print:

```text
ts_ns: integer nanoseconds
taker_side: bid or ask
price: integer tick price
qty: integer quantity
trade_id: optional venue trade ID
seq: optional sequence
```

The adapters in `src/trilobite_sim/adapters.py` parse the current example files:

```text
order_book_example.jsonl -> BookLevelEvent stream
trades_example.csv       -> TradeEvent stream
```

All prices and quantities are Decimal-normalized to integers before entering the
book. The current default scales are:

```text
price_scale = 10
qty_scale = 1_000_000
```

Those are adapter defaults for the example files, not a final symbol-definition
system.

## Stream Merge

The `merge_market_streams` helper implements the seesaw merge:

```python
events = merge_market_streams(order_book_events, trade_events)
```

It assumes each input stream is already chronological. It does not sort full
files in memory. It keeps one pending event from each stream and yields the
lowest timestamp. If timestamps tie, stream order and then input order are the
tie-breakers.

## Synthetic Queue Model

Because L2 data only gives visible quantity at each price level, we do not know
individual resting orders. The POC models each price level as chunks:

```text
market chunk(s)
our order chunk(s)
```

When our limit order joins an existing visible level, `placement_ahead_fraction`
places it inside the market quantity:

```text
0.0 -> no visible quantity ahead of us
0.5 -> half of visible quantity ahead of us
1.0 -> all visible quantity ahead of us
```

This is a tunable assumption. A conservative baseline is usually closer to the
back of the visible level. A less conservative model can place us closer to the
front.

When visible market quantity shrinks from book deltas, the POC applies
`optimistic_cancel_probability`:

```text
0.0 -> reductions come from behind us first
1.0 -> reductions come from ahead of us first
0.5 -> split reductions evenly between behind and ahead
```

This setting only applies to book-size reductions. Trades consume from the front
of the queue. If a trade reaches our chunk, the simulator emits a maker
`FillEvent`.

## Known L2 Limitations

This model cannot perfectly reconstruct queue position because the files do not
contain order-level adds, cancels, modifies, or per-order IDs for the whole
market.

The same L2 quantity change could represent:

```text
one order of 3
three orders of 1
an order modification
an aggregation artifact
```

The POC deliberately treats those as visible quantity changes at a level and
uses the tunable queue model to decide how much they affect our position.

For exact queue replay, we would need L3/MBO data. With L2 data, this simulator
is useful for controlled conservative/optimistic assumptions, not perfect market
reconstruction.

## Running It

Run the minimal example:

```bash
python3 examples/replay_poc.py
```

Expected shape:

```text
actions
limit order_id=1 side=bid price=100 qty=3 ts_ns=1
fills
fill order_id=1 side=bid price=100 qty=2 maker=True ts_ns=2
final_bid_queue
...
```

Run the test suite:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests
```

The tight behavioral tests live in:

```text
tests/test_queue.py
tests/test_book.py
tests/test_replay_loop.py
tests/test_adapters.py
tests/test_merge.py
```

`tests/test_queue.py` is the most important proof point for queue mechanics. It
covers placement, front-first trade consumption, market reductions, and the
`optimistic_cancel_probability` behavior.

## Current Module Map

```text
src/trilobite_sim/events.py    canonical events and order actions
src/trilobite_sim/queue.py     synthetic price-level queue mechanics
src/trilobite_sim/book.py      single-symbol replay book
src/trilobite_sim/strategy.py  strategy protocol and one-shot test strategy
src/trilobite_sim/replay.py    event loop
src/trilobite_sim/adapters.py  example file parsers
src/trilobite_sim/merge.py     chronological stream zipper
```

## Next Likely Steps

The most useful next additions are:

```text
strategy cancel action execution
market order action execution
serialized market-data event stream writer/reader
symbol definition integration for scales and tick sizes
sample-file replay example using adapters plus merge_market_streams
fee model hook that distinguishes maker and taker fills
```
