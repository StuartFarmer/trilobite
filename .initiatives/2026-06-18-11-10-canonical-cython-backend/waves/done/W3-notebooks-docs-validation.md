# W3: Notebooks Docs Validation

**Status**: DONE
**Entry**:
W1 and W2 complete.
**Exit**:
Docs and notebooks present the canonical Cython-first backend path, and the
full validation gate passes.
**Parallelization**:
3 independent tickets, then 1 join ticket: S3.1 docs, S3.2 notebooks, S3.3
benchmarks, then S3.4 validation.
**Deliverables**:
D3, D4, D5

## Tickets
- S3.1-readme-backend-policy.md
- S3.2-product-notebook-migration.md
- S3.3-benchmark-backend-reporting.md
- S3.4-full-validation.md

## Exit Criteria
- [x] README and product notebooks use the backend resolver as the main path.
- [x] Manual Cython import checks remain only in low-level/internal notebooks.
- [x] Full coverage, Cython build, notebook checks, and reproducible benchmarks
  pass.

## Validation

- `scripts/build_cython.sh` passed.
- `scripts/test_full_coverage.sh` passed: 246 tests, 100% branch coverage.
- Touched notebooks `04`, `06`, `07`, and `08` executed under Python 3.14.
- `EVENTS=1000 REPEATS=1 WARMUPS=0 OUTPUT=/tmp/trilobite_replay_perf_backend_policy.json scripts/run_reproducible_perf.sh`
  passed.
- `git diff --check` passed.
