# W2: Typed Queue Chunk Storage

**Status**: todo
**Parallelization**: Sequential

## Goal

Replace Python list chunk operations in the optimized queue path with typed
storage while preserving snapshots and compatibility APIs.

## Tickets
- S2.1-typed-chunk-container.md
- S2.2-front-consume-with-head-index.md
- S2.3-reduction-without-list-deletes.md

## Exit Criteria
- Queue parity tests still pass.
- Optimized batch path avoids front `del list[0]` in the hot consume loop.
- Benchmark shows whether typed storage improved fill-heavy replay.

