# W1: Analyzer Skeleton And Core Metrics

**Status**: TODO
**Entry**:
Lean simulation outputs exist, but no analyzer package exists.
**Exit**:
Analyzer base/export package exists with inventory and fill metrics analyzers under focused test coverage.
**Parallelization**:
Sequential (1 owner): skeleton first, core analyzers second, tests third.
**Deliverables**:
D1, D2

## Tickets
- S1.1-analyzer-package-skeleton.md
- S1.2-inventory-analyzer.md
- S1.3-fill-metrics-analyzer.md
- S1.4-core-analyzer-tests.md

## Exit Criteria
- [ ] `trilobite_sim.analyzers` imports cleanly.
- [ ] Inventory analyzer works with only actions/responses.
- [ ] Fill metrics analyzer works with only actions/responses.
- [ ] Focused analyzer tests pass.
