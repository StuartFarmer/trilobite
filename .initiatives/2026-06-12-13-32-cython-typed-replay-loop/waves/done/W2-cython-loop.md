# W2: Cython Loop

**Status**: DONE
**Entry**:
W1 typed batch contract and Python reference semantics are in place.
**Exit**:
Cython processes typed batches in a compiled loop and emits deterministic compact
results.
**Parallelization**:
Sequential (1 owner) because this wave edits the same Cython extension and build
surface.
**Deliverables**:
D2

## Tickets
- S2.1-build-surface-for-loop-module.md
- S2.2-typed-loop-implementation.md
- S2.3-compact-output-buffer.md

## Exit Criteria
- [x] Cython build includes the new loop module or functions.
- [x] Loop consumes typed buffers without per-event Python callbacks.
- [x] Output shape is compact and stable.

## Working Notes
- 2026-06-12: Added and built `trilobite_sim_cython.typed_replay`.
- 2026-06-12: Direct smoke test matched Python reference output for the
  quoteable-spread scenario.
