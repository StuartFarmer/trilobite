# W1: Event And Action Primitives

**Status**: DONE
**Entry**:
`INITIATIVE.md`, `REPORT.md`, and `docs/strategy_loop_mvp.md` exist.
**Exit**:
Generic event shape and action normalization are implemented with focused tests.
**Parallelization**:
2 parallel tracks: Track A = S1.1 event primitive, Track B = S1.2 action normalization, then S1.3 joins with compatibility tests.
**Deliverables**:
D1

## Tickets
- S1.1-event-dataclass.md
- S1.2-normalize-actions.md
- S1.3-primitive-compatibility-tests.md

## Exit Criteria
- [x] Generic `Event` is available from the public Python package surface.
- [x] `normalize_actions()` handles `None`, one action, list, and tuple.
- [x] Existing canonical action dataclasses remain unchanged.

## Result

Added `Event` to `trilobite_sim.events` and `normalize_actions()` to `trilobite_sim.replay`.

## Validation

- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_strategy_loop`
- `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_events tests.test_strategy tests.test_replay_loop`
