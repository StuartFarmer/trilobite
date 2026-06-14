# T8: Order ID Index

## Status

Complete

## Goal

Add compiled order lookup by user order id.

## Scope

- Add an order id index suitable for lifecycle actions.
- Decide duplicate order-id behavior.
- Keep behavior deterministic and documented.

## Acceptance

- Cancels/reduces/replaces can find active orders in compiled replay.

## Result

Added C++ map lookup keyed by `order_id`. Duplicate ids raise `ValueError`, and missing cancels return `False`.
