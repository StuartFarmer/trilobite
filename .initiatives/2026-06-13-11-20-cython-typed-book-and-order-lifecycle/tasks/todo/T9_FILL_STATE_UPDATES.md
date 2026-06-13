# T9: Fill State Updates

## Goal

Update compiled order state when fills occur.

## Scope

- Decrement remaining quantity on fills.
- Mark filled orders complete.
- Preserve partial-fill state.

## Acceptance

- Golden fixtures verify open, partial, and fully filled orders.

