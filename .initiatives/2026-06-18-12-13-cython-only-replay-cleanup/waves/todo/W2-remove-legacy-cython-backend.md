# W2: Remove Legacy Cython Backend

**Status**: TODO
**Entry**:
Typed Cython resolver path is canonical and product code no longer needs Python
fallback.
**Exit**:
`CythonReplayEngine` is gone; all Cython object replay tests use
`CythonTypedReplayEngine`.
**Parallelization**:
2 parallel tracks after S2.1: Track A = S2.2 test migration, Track B = S2.3
typed state-view completeness.
**Deliverables**:
D3, D4

## Tickets
- S2.1-remove-cython-replay-engine.md
- S2.2-migrate-cython-contract-tests.md
- S2.3-complete-typed-state-view.md

## Exit Criteria
- [ ] No public export or source definition of `CythonReplayEngine` remains.
- [ ] Cython contract tests exercise `CythonTypedReplayEngine` only.
- [ ] Strategy state can inspect typed Cython order state where available.
