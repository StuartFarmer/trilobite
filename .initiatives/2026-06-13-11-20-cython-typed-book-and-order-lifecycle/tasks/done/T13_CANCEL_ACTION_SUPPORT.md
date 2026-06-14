# T13: Cancel Action Support

## Status

Complete

## Goal

Implement compiled cancel behavior for user orders.

## Scope

- Locate active order.
- Remove or deactivate its queue participation.
- Mark order cancelled.

## Acceptance

- Cancelled orders receive no later fills.
- Invalid cancels have deterministic behavior.

## Result

Added `CancelOrderAction` handling to Python replay, Cython object path, and Cython batch path. Missing cancels are no-ops.
