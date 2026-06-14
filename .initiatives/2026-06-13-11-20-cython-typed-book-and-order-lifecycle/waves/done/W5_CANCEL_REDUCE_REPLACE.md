# W5: Cancel, Reduce, Replace

## Status

Complete

## Objective

Add compiled lifecycle mutation operations.

## Tickets

- `T13_CANCEL_ACTION_SUPPORT.md`
- `T14_REDUCE_ACTION_SUPPORT.md`
- `T15_REPLACE_ACTION_SUPPORT.md`

## Result

Added Python reference and Cython support for cancel, reduce, and replace lifecycle actions.

Semantics:

- Cancel removes the live user chunk if present.
- Reduce lowers remaining user quantity without moving queue position.
- Same-price replace to a lower or equal size keeps priority.
- Price-changing or size-increasing replace is cancel-plus-new and loses priority.
- Missing lifecycle targets are deterministic no-ops.

## Validation

- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_book`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_queue`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_event_batch`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_backend_contract`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
