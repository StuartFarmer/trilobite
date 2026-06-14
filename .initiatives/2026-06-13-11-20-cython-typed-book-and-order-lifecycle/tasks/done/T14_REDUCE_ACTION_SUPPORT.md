# T14: Reduce Action Support

## Status

Complete

## Goal

Implement compiled size reductions.

## Scope

- Add or finalize a Python reference reduce action if needed.
- Reduce remaining quantity without improving queue priority.
- Define behavior when reduce quantity exceeds remaining quantity.

## Acceptance

- Reduced orders preserve position semantics and match Python reference.

## Result

Added `ReduceOrderAction`. Reductions lower the matching user chunk in place and remove the chunk if quantity reaches zero.
