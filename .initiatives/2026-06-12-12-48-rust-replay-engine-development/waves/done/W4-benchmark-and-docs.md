# W4: Benchmark And Docs

**Status**: DONE
**Entry**:
Compiled backend passes targeted parity fixtures or limitations are explicit.
**Exit**:
Benchmark path and Rust development documentation are in place.
**Parallelization**:
2 parallel tracks: Track A = benchmark integration, Track B = documentation; final validation joins both.
**Deliverables**:
D4, D5

## Tickets
- S4.1-compiled-benchmark-hook.md
- S4.2-boundary-overhead-measurement.md
- S4.3-rust-engine-docs.md
- S4.4-final-validation.md

## Exit Criteria
- [x] Benchmark can report compiled backend results when available.
- [x] Boundary overhead is measured or explicitly deferred.
- [x] Rust engine docs capture build, test, parity, and next steps.

## Working Notes
- 2026-06-12: Started W4 execution.
- 2026-06-12: Added optional compiled benchmark cases and measured the
  per-event PyO3 boundary. A 100,000-event validation run measured
  `compiled_pure_updates` at about 0.32M/s versus Python `pure_market_updates`
  at about 5.42M/s. The 1,000,000-event benchmark showed the same conclusion:
  Rust should own the replay loop and strategy callback, or calls should be
  batched.
- 2026-06-12: Added Rust backend docs and a compiled strategy options doc
  covering Rust-native, Numba, and Cython lanes.
- 2026-06-12: Final validation passed:
  `PYTHONPATH=src:.python-extensions PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
  and `cargo test --offline`.
