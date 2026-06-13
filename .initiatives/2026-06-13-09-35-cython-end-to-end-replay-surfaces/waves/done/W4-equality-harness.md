# W4: Equality Harness

**Status**: done
**Parallelization**: Sequential

## Goal

Prove the end-to-end typed Cython loop matches Python reference behavior for its
supported policy.

## Tickets
- S4.1-one-shot-run-replay-parity.md
- S4.2-fill-row-parity.md
- S4.3-action-row-parity.md
- S4.4-snapshot-boundary-check.md

## Exit Criteria
- Tests compare Cython typed loop results against `run_replay`.
- Cython tests skip cleanly if extension is unavailable.
- Python-only suite remains valid.

## Validation
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_replay_loop tests.test_cython_event_batch`
