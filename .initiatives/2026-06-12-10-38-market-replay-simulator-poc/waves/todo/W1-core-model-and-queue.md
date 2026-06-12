# W1: Core Model And Queue Mechanics

**Status**: TODO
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
- [ ] `python -m pytest tests/test_events.py tests/test_queue.py` passes.
- [ ] Queue behavior is inspectable from tests without fixture complexity.
- [ ] No adapter or file parsing logic leaks into queue tests.
