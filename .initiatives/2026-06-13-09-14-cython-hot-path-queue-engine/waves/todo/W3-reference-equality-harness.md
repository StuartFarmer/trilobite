# W3: Reference Equality Harness

**Status**: todo
**Parallelization**: Sequential

## Goal

Strengthen parity testing between Python reference replay and optimized Cython
batch replay across representative market/action streams.

## Tickets
- S3.1-golden-fixture-batch-parity.md
- S3.2-generated-stream-parity.md
- S3.3-error-boundary-parity.md

## Exit Criteria
- Optimized path is tested against all supported queue fixtures.
- Generated deterministic streams compare fill columns against Python reference.
- Unsupported actions/events fail clearly.

