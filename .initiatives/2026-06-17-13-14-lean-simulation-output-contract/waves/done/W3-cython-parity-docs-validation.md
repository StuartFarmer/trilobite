# W3: Cython Parity, Docs, And Validation

**Status**: DONE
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
- [x] Cython output tests compare lean action/response rows.
- [x] Documentation names only the three-table model and defers analyzers.
- [x] Notebook integration presents output rows and test-local derived assertions only.
- [x] Full coverage gate passes.

## Progress
- 2026-06-17: Started Cython parity/docs/validation wave.
- 2026-06-17: Added Cython batch adapters to lean output rows and parity tests.
- 2026-06-17: Updated README and notebook wording around the three-table output boundary.
- 2026-06-17: Verified `COVERAGE_JSON=/tmp/trilobite_coverage_final.json scripts/test_full_coverage.sh` passes with 212 tests and 100% coverage.
