# T9: Fill State Updates

## Status

Complete

## Goal

Update compiled order state when fills occur.

## Scope

- Decrement remaining quantity on fills.
- Mark filled orders complete.
- Preserve partial-fill state.

## Acceptance

- Golden fixtures verify open, partial, and fully filled orders.

## Result

Added fill update behavior that decrements remaining quantity and marks orders partial or filled. Tests cover invalid fill quantities and filled/cancelled order protection.
