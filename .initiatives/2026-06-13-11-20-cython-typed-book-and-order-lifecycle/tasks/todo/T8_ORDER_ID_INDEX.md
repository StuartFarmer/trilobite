# T8: Order ID Index

## Goal

Add compiled order lookup by user order id.

## Scope

- Add an order id index suitable for lifecycle actions.
- Decide duplicate order-id behavior.
- Keep behavior deterministic and documented.

## Acceptance

- Cancels/reduces/replaces can find active orders in compiled replay.

