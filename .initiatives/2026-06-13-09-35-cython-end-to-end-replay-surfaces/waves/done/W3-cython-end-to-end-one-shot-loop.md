# W3: Cython End-To-End One-Shot Loop

**Status**: done
**Parallelization**: Sequential

## Goal

Implement a Cython-owned replay loop for a compiled one-shot limit strategy.

## Tickets
- S3.1-typed-one-shot-policy.md
- S3.2-compiled-replay-loop-ordering.md
- S3.3-action-and-fill-result-output.md
- S3.4-extension-registration.md

## Exit Criteria
- Cython loop consumes typed market rows and emits typed actions/fills.
- Event/action ordering matches `run_replay`.
- Extension builds and imports optionally.

## Validation
- `UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_replay_loop tests.test_cython_event_batch`
