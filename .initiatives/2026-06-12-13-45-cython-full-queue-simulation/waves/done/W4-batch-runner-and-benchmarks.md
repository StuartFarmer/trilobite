# W4: Batch Runner And Benchmarks

**Status**: DONE
**Entry**:
Cython backend passes golden parity through one-step contract methods.
**Exit**:
Typed batch queue runner and benchmark cases exist without changing default
runtime behavior.
**Parallelization**:
2 parallel tracks: Track A = typed batch/action runner; Track B = benchmark
integration. Join on benchmark smoke and parity rerun.
**Deliverables**:
D4

## Tickets
- S4.1-typed-order-action-batch.md
- S4.2-cython-batch-queue-runner.md
- S4.3-benchmark-integration.md
- S4.4-boundary-result-notes.md

## Exit Criteria
- [x] Batch runner processes typed market and limit-action rows.
- [x] Benchmarks report Cython queue backend cases only when available.
- [x] Results distinguish object-step, batch-construction, and compiled-loop costs.

## Working Notes
- 2026-06-12: Added typed order-action batches, Cython queue batch runner, and
  queue backend benchmark cases. Validation passed with and without Cython on
  `PYTHONPATH`.
