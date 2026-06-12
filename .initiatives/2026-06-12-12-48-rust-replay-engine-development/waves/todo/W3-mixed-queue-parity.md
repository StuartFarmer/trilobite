# W3: Mixed Queue Parity

**Status**: TODO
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
- [ ] Promotion maker-fill fixture passes.
- [ ] Reduction then fill fixture passes.
- [ ] Rust unit tests mirror golden fixture semantics.
