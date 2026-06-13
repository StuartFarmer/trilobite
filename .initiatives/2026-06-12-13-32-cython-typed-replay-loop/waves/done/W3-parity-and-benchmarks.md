# W3: Parity And Benchmarks

**Status**: DONE
**Entry**:
Cython typed loop builds and returns deterministic outputs.
**Exit**:
Parity tests and benchmark cases prove the Cython loop's correctness and
boundary costs.
**Parallelization**:
2 parallel tracks after W2: Track A = parity tests; Track B = benchmark cases.
Track B must not publish conclusions until Track A passes.
**Deliverables**:
D3, D4

## Tickets
- S3.1-built-extension-parity-tests.md
- S3.2-no-extension-skip-path.md
- S3.3-benchmark-cases.md
- S3.4-benchmark-result-notes.md

## Exit Criteria
- [x] Built-extension parity tests pass against the Python reference.
- [x] Default no-Cython suite still passes.
- [x] Benchmarks clearly separate object-loop, batch-construction, and compiled-loop cost.

## Working Notes
- 2026-06-12: Built-extension parity tests passed with 5 tests.
- 2026-06-12: Default suite passed with no Cython path: 60 tests, 8 skipped.
- 2026-06-12: Benchmark smoke runs passed with and without the Cython extension.
  The built-extension run measured `cython_typed_loop` at about 8.80M effective
  rows/s versus `python_typed_reference` at about 4.24M effective rows/s, with
  `event_batch_build` at about 3.35M events/s.
