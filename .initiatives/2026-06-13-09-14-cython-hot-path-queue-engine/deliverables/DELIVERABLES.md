# Deliverables

## D1: Primitive Batch Fill Path
- Add an optimized Cython batch replay path that emits fill columns directly.
- Preserve existing object-level Cython API behavior.

## D2: Typed Queue Storage Plan And Implementation
- Introduce typed queue chunk storage after primitive fill parity is established.
- Keep snapshots and object API compatibility intact.

## D3: Equality Tests
- Compare optimized Cython batch fills against Python reference replay.
- Cover maker fills, reductions, multi-order fill ordering, ask-side fills, and
  delete behavior.

## D4: Benchmark Reporting
- Report optimized hot-path throughput separately.
- Document remaining bottlenecks and the next compiled-code transition point.

