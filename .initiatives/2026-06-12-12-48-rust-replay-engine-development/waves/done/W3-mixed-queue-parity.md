# W3: Mixed Queue Parity

**Status**: DONE
**Entry**:
Pure-market compiled backend parity works through Python contract tests.
**Exit**:
Rust backend passes all current golden fixtures or documents exact unsupported gaps.
**Parallelization**:
Sequential (1 owner): queue state, promotion/fills, reduction policy, fixture parity.
**Deliverables**:
D3

## Tickets
- S3.1-rust-queue-state.md
- S3.2-limit-promotion-and-fills.md
- S3.3-reduction-policy.md
- S3.4-all-fixture-parity.md

## Exit Criteria
- [x] Promotion maker-fill fixture passes.
- [x] Reduction then fill fixture passes.
- [x] Rust unit tests mirror golden fixture semantics.

## Working Notes
- 2026-06-12: Rust unit tests now mirror all three current golden fixtures.
- 2026-06-12: Compiled backend passes Python backend contract tests with no
  skips when `.python-extensions` is on `PYTHONPATH`.
