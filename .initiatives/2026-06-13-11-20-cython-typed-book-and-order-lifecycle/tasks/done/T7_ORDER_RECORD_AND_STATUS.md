# T7: Order Record And Status

## Status

Complete

## Goal

Define typed order state for the compiled backend.

## Scope

- Track order id, side, price, original quantity, remaining quantity, accepted timestamp, and status.
- Define status constants shared by tests.

## Acceptance

- Python can inspect order records after replay.

## Result

Added typed `_OrderRecord` and exported order status constants for open, partial, filled, cancelled, and replaced states.
