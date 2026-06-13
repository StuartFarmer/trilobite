# W1: Typed Result Surfaces

**Status**: done
**Parallelization**: Sequential

## Goal

Add typed fill and replay-result batch surfaces without changing runtime
behavior.

## Tickets
- S1.1-cython-fill-batch.md
- S1.2-replay-result-batch.md
- S1.3-materializers-to-python-objects.md

## Exit Criteria
- Typed fill/action/replay result classes validate matching column lengths.
- Fill materialization produces canonical `FillEvent` objects.
- Existing event/action batch tests still pass.

## Validation
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_event_batch`
