# Deliverables

## D1: Typed Book-Level Store

Implement a Cython typed side-book structure that replaces Python dict price-level storage for the new backend.

Acceptance:

- Insert/update/delete price levels work for bids and asks.
- Best bid and best ask are deterministic.
- Sparse prices are supported.
- Existing dict-backed path remains available.

## D2: Book Event Parity

Replay market-data book events through the typed store and prove parity with the Python reference and current Cython behavior where applicable.

Acceptance:

- Tests cover book add/update/delete sequences.
- Tests cover crossed and uncrossed best-price conditions.
- Snapshots match expected price/quantity levels.

## D3: Compiled Order Registry

Add typed user-order lifecycle tracking to Cython.

Acceptance:

- Orders can be accepted, partially filled, filled, cancelled, reduced, and replaced.
- Invalid lifecycle operations have deterministic simulator behavior.
- Tests can inspect final order state from Python.

## D4: Market Order Hot Path

Implement market-order execution in the compiled replay backend.

Acceptance:

- Market orders consume opposite-side liquidity.
- Fills occur at maker prices.
- Partial fills and empty-book behavior are tested.
- Python and Cython outputs match on golden fixtures.

## D5: Cancel/Reduce/Replace Hot Path

Implement compiled cancel, reduce, and replace support.

Acceptance:

- Cancel prevents future fills.
- Reduce lowers remaining quantity without improving queue priority.
- Replace semantics are documented and tested.
- Same stream produces equivalent lifecycle state in Python and Cython.

## D6: Performance And Documentation

Benchmark and document the new backend.

Acceptance:

- Benchmarks compare Python, dict-backed Cython, and typed Cython.
- Docs explain when to use each backend.
- Docs record queue and lifecycle semantics clearly.

