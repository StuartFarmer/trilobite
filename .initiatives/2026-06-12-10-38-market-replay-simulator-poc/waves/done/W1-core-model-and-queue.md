# W1: Core Model And Queue Mechanics

**Status**: DONE
**Entry**:
Analysis and planning are complete.
**Exit**:
The Python scaffold, event model, and synthetic queue mechanics are implemented with focused unit tests.
**Parallelization**:
Sequential (1 owner): scaffold -> event model -> queue mechanics.
**Deliverables**:
D1, D2, D3

## Tickets
- S1.1-python-scaffold.md
- S1.2-canonical-events.md
- S1.3-synthetic-queue.md
- S1.4-queue-tests.md

## Exit Criteria
- [x] Equivalent validation passes with `PYTHONPATH=src python3 -m unittest tests.test_events tests.test_queue`; `pytest` is not installed locally.
- [x] Queue behavior is inspectable from tests without fixture complexity.
- [x] No adapter or file parsing logic leaks into queue tests.

## Working Notes
- 2026-06-12: Started W1 execution.
- 2026-06-12: Implemented Python scaffold, canonical events, synthetic queue, and tight queue tests.
- 2026-06-12: `PYTHONPATH=src python3 -m unittest discover -s tests` passes 19 tests.
- 2026-06-12: The pytest-specific command could not be run because `pytest` is not installed; unittest validation covers the same tests.
- 2026-06-12: Updated reduction semantics to `optimistic_cancel_probability` in `[0, 1]`; full unittest suite now passes 21 tests.
