# W2: Tests And Parity Policy

**Status**: TODO
**Entry**:
W1 backend resolver API is implemented.
**Exit**:
Tests encode Cython-first product behavior, Python fallback behavior, and
retained parity coverage.
**Parallelization**:
2 parallel tracks after resolver lands: Track A = S2.1 -> S2.2 resolver/loop
tests, Track B = S2.3 -> S2.4 Cython parity policy cleanup.
**Deliverables**:
D2

## Tickets
- S2.1-resolver-unit-tests.md
- S2.2-strategy-loop-backend-tests.md
- S2.3-cython-parity-test-cleanup.md
- S2.4-coverage-and-negative-paths.md

## Exit Criteria
- [ ] `auto` preference and fallback are tested without relying on local build
  state.
- [ ] Explicit `cython` mode fails loudly when unavailable.
- [ ] Parity tests remain but stop teaching object Cython as the product
  default.
