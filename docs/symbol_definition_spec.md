# Symbol Definition Spec

This is a later-work note for instrument metadata. The first replay loop can
manually provide these variables in code or config. Eventually, each event file
should be paired with a symbol definition so integer event rows can be converted
back into real prices, quantities, notional values, fees, and PnL.

## Purpose

The order-event file should stay compact and integer-only:

```text
ts,event,order_id,side,price,qty
```

The symbol definition explains what those integers mean for a specific
instrument.

For a single-symbol backtest, this metadata is enough to reconstruct:

```text
real price
real quantity
notional value
PnL
maker/taker fees
display formatting
```

## Initial Shape

```yaml
version: 1
symbol: ES
display_name: E-mini S&P 500
venue: CME
asset_class: future
currency: USD

price:
  representation: ticks
  tick_size: "0.25"
  min_tick: 1

quantity:
  lot_size: "1"
  min_qty: "1"

contract:
  multiplier: "50"
  quote_currency: USD
  settlement_currency: USD

fees:
  maker:
    amount: "0.00"
    unit: per_contract
  taker:
    amount: "0.00"
    unit: per_contract
```

## Required Concepts

| Field | Meaning |
| --- | --- |
| `symbol` | Instrument identifier used by the event file or strategy. |
| `venue` | Trading venue or exchange. Useful because tick, fee, and session rules are venue-specific. |
| `asset_class` | Instrument family such as `equity`, `future`, `crypto_spot`, `crypto_perp`, or `fx`. |
| `currency` | Main quote/PnL currency. |
| `price.tick_size` | Smallest legal price increment in real units. |
| `price.representation` | How integer event prices should be interpreted. Initial recommendation: `ticks`. |
| `quantity.lot_size` | Real quantity represented by one integer quantity unit. |
| `quantity.min_qty` | Minimum legal order quantity. |
| `contract.multiplier` | Multiplier used to convert price movement into notional/PnL. |
| `fees.maker` | Fee or rebate applied to resting liquidity. |
| `fees.taker` | Fee applied to liquidity-taking fills. |

## Price Reconstruction

When `price.representation = ticks`, event rows store price as an integer number
of ticks.

Example:

```text
stored price = 20101
tick_size = 0.25
real price = 20101 * 0.25 = 5025.25
```

This keeps the matching engine exact and avoids floating point comparisons during
book operations.

## Quantity Reconstruction

For instruments that trade whole contracts or shares:

```text
stored qty = 3
lot_size = 1
real qty = 3
```

For fractional instruments:

```text
stored qty = 1500000
lot_size = 0.000001
real qty = 1.5
```

## PnL And Notional

For futures-style contracts:

```text
notional = real price * real qty * contract_multiplier
PnL = price_delta * real qty * contract_multiplier
```

For spot-style instruments:

```text
notional = real price * real qty
PnL = price_delta * real qty
```

The `asset_class` and `contract.multiplier` fields should drive this logic.

## Fee Model

Fees should be applied from fill roles:

```text
taker order -> taker fee
maker/resting order -> maker fee or rebate
```

The event file does not need to encode maker/taker directly. The matching engine
returns fill metadata that identifies the taker and maker orders.

Potential fee units:

```text
per_contract
per_share
notional_bps
quote_amount
```

## Later Extensions

Possible future fields:

```text
session calendar
trading hours
price bands
minimum notional
margin model
settlement rules
rebate tiers
venue-specific order types
display decimals
```
