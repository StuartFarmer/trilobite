# Cython Typed Book And Order Lifecycle

## Status

Planned

## Objective

Move the Cython replay backend beyond the proof-of-concept hot path by replacing Python `dict` price-level storage with typed Cython/C++ book structures and adding compiled support for the order lifecycle operations needed by the strategy loop: market orders, cancels, reduces, replaces, and order state tracking.

## Why This Matters

The current Cython path proves that the queue model and replay loop can run much faster than the pure Python reference while remaining easy to call from notebooks and Python strategies. The remaining bottleneck and missing behavior are now clear:

- Book levels are still keyed through Python dictionaries in the Cython backend.
- The compiled loop primarily handles limit-order placement.
- User order lifecycle state is not yet tracked centrally in the compiled layer.
- Market orders, cancels, reduces, and replaces need compiled implementations before this can become the main simulator core.

This initiative keeps the Python implementation as the reference model while building a parallel compiled implementation that can be validated by equality tests and benchmarks.

## Non-Goals

- Do not delete or replace the Python reference implementation.
- Do not remove the existing dict-backed Cython path until typed parity and benchmark evidence exist.
- Do not implement venue-specific order-entry rules beyond the generic simulator semantics needed by the POC.
- Do not optimize binary event storage in this initiative unless it is required for typed lifecycle testing.

## Success Criteria

- The Cython backend has a typed side-book structure for price level lookup, best-price traversal, and level mutation.
- Limit-order behavior remains parity-tested against the current Python reference.
- Market-order behavior is implemented and parity-tested.
- Cancel, reduce, and replace behavior have explicit simulator semantics, Python reference coverage, and Cython parity tests.
- Compiled order tracking records open, partially filled, filled, cancelled, reduced, and replaced states.
- Benchmarks compare old dict-backed Cython, typed Cython, and Python reference paths.
- Documentation explains the lifecycle semantics and the remaining assumptions.

