# T13: Cancel Action Support

## Goal

Implement compiled cancel behavior for user orders.

## Scope

- Locate active order.
- Remove or deactivate its queue participation.
- Mark order cancelled.

## Acceptance

- Cancelled orders receive no later fills.
- Invalid cancels have deterministic behavior.

