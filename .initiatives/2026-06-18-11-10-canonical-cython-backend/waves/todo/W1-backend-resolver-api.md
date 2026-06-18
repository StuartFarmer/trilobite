# W1: Backend Resolver API

**Status**: TODO
**Entry**:
Analysis and planning artifacts exist.
**Exit**:
The canonical replay API resolves `auto`, `cython`, `python`, and injected
engine modes.
**Parallelization**:
Sequential (1 owner). Engine API changes must land before tests and notebooks
can converge.
**Deliverables**:
D1

## Tickets
- S1.1-backend-selection-contract.md
- S1.2-resolver-implementation.md
- S1.3-strategy-loop-api-migration.md

## Exit Criteria
- [ ] Backend selection names and failure behavior are explicit.
- [ ] `run_strategy_loop` no longer constructs Python directly as its default
  policy.
- [ ] Existing injected-engine behavior remains supported.
