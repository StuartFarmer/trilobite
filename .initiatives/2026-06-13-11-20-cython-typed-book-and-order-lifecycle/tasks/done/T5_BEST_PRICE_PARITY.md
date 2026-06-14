# T5: Best Price Parity

## Status

Complete

## Goal

Prove best bid/ask behavior matches the reference.

## Scope

- Cover empty book.
- Cover sparse prices.
- Cover deletion of the current best price.
- Cover re-insertion around the best price.

## Acceptance

- Python reference and typed Cython best-price outputs match on fixtures.

## Result

Tests cover sparse prices, best-price deletion, and reinsertion around the best level.
