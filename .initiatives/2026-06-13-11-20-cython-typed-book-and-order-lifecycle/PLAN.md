# Execution Plan

## Wave 1: Typed Book Store Skeleton

Goal: introduce typed price-level storage without changing external behavior.

- Create a typed Cython side-book container.
- Keep dict-backed Cython backend available.
- Add snapshot/debug adapters for assertions.
- Add minimal tests for insert, lookup, delete, and best-price traversal.

## Wave 2: Book Event Parity

Goal: route market-data book events through the typed store and prove parity.

- Apply level set/update/delete events to typed books.
- Preserve bid/ask ordering semantics.
- Validate best bid/ask behavior across sparse prices.
- Benchmark typed lookup/traversal against Python dict-backed Cython.

## Wave 3: Compiled Order Registry

Goal: centralize user order lifecycle state in Cython.

- Add typed order record/status definitions.
- Track order id, side, price, original quantity, remaining quantity, queue quantities, and status.
- Update registry on acceptance, partial fill, full fill, cancel, reduce, and replace.
- Add Python-facing inspection helpers for tests and notebooks.

## Wave 4: Market Order Support

Goal: implement compiled taker orders.

- Add market-order action handling to typed action batches and Cython replay.
- Consume the opposite side best levels until quantity is exhausted or book is empty.
- Emit fills at maker prices.
- Track taker fees/metadata at the action/fill layer only if the current fill model supports it cleanly.

## Wave 5: Cancel, Reduce, Replace Support

Goal: implement lifecycle mutations with explicit queue semantics.

- Add or finalize Python reference action objects for reduce and replace.
- Add Cython action encodings for cancel, reduce, and replace.
- Implement cancel by removing the user order from active tracking and level participation.
- Implement reduce without queue improvement.
- Implement replace with clear priority rules:
  - price-changing replace re-enters queue at the new price;
  - same-price size reduction keeps priority;
  - same-price size increase is treated as cancel-plus-new or rejected, depending on chosen simulator semantics.

## Wave 6: Parity, Benchmarks, Docs

Goal: make the new backend trustworthy and measurable.

- Add golden lifecycle fixtures.
- Add equality tests across Python reference and typed Cython paths.
- Add benchmarks for:
  - Python reference,
  - dict-backed Cython,
  - typed Cython.
- Document lifecycle semantics and integration guidance.
- Update notebooks only where necessary to expose the new backend cleanly.

