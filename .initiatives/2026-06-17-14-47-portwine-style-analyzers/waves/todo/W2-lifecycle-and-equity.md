# W2: Lifecycle And Equity

**Status**: TODO
**Entry**:
Core analyzer package and response-derived metrics are available.
**Exit**:
Order lifecycle and equity analyzers are implemented with deterministic tests.
**Parallelization**:
2 parallel tracks after W1: Track A = S2.1 -> S2.2 order lifecycle, Track B = S2.3 -> S2.4 equity and market marks.
**Deliverables**:
D3, D4

## Tickets
- S2.1-order-lifecycle-shape.md
- S2.2-order-lifecycle-tests.md
- S2.3-equity-mark-reconstruction.md
- S2.4-equity-analyzer-tests.md

## Exit Criteria
- [ ] Order lifecycle report derives from actions/responses only.
- [ ] Equity analyzer receives market events through configuration.
- [ ] Equity analyzer returns cash, position, mark, inventory value, and equity rows.
- [ ] Lifecycle/equity tests pass.
