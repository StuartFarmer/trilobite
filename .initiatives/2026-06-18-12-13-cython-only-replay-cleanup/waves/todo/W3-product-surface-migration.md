# W3: Product Surface Migration

**Status**: TODO
**Entry**:
Canonical typed Cython backend is the only replay implementation surface.
**Exit**:
Runtime APIs, tests, examples, notebooks, docs, and benchmarks no longer depend
on Python replay paths.
**Parallelization**:
3 parallel tracks after S3.1: Track A = S3.2 tests, Track B = S3.3 notebooks
and examples, Track C = S3.4 docs and benchmarks.
**Deliverables**:
D4, D5

## Tickets
- S3.1-backend-first-replay-api.md
- S3.2-replace-python-oracle-tests.md
- S3.3-migrate-notebooks-and-examples.md
- S3.4-migrate-docs-and-benchmarks.md

## Exit Criteria
- [ ] Product replay APIs no longer accept `book=MarketReplayBook`.
- [ ] Tests do not use Python replay as the behavior oracle.
- [ ] Product notebooks/examples run through typed Cython.
- [ ] README and benchmark docs describe typed Cython as the canonical backend.
