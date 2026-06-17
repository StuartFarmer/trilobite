# W3: Cython Parity, Docs, And Validation

**Status**: TODO
**Entry**:
Python replay emits lean output rows and Python tests are migrated.
**Exit**:
Cython parity and docs align to the lean output contract, and the full coverage gate passes.
**Parallelization**:
2 parallel tracks after W2: Track A = S3.1 -> S3.2 for Cython parity, Track B = S3.3 for docs/example wording; S3.4 joins for final validation.
**Deliverables**:
D4, D5, D6

## Tickets
- S3.1-cython-output-adapters.md
- S3.2-cython-parity-tests.md
- S3.3-contract-docs-and-notebook.md
- S3.4-final-validation.md

## Exit Criteria
- [ ] Cython output tests compare lean action/response rows.
- [ ] Documentation names only the three-table model and defers analyzers.
- [ ] Notebook integration presents output rows and test-local derived assertions only.
- [ ] Full coverage gate passes.
