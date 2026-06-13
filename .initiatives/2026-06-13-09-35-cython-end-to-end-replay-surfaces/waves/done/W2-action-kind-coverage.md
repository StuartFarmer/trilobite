# W2: Action Kind Coverage

**Status**: done
**Parallelization**: Sequential

## Goal

Make typed order-action encoding explicit for supported and unsupported action
kinds.

## Tickets
- S2.1-action-kind-constants.md
- S2.2-market-action-batch-encoding.md
- S2.3-unsupported-cancel-boundary.md

## Exit Criteria
- Limit and market action rows have explicit typed encodings.
- Unsupported cancel rows fail clearly in hot-path APIs until implemented.
- Python reference behavior remains unchanged.

## Validation
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_event_batch`
