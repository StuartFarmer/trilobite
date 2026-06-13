# W1: Typed Event Contract

**Status**: DONE
**Entry**:
Current Cython prototype and Python event dataclasses exist.
**Exit**:
A typed event batch contract and Python adapter are tested without requiring the
Cython extension.
**Parallelization**:
2 parallel tracks: Track A = event batch API and adapters; Track B = reference
signal semantics and docs notes. Join on tests.
**Deliverables**:
D1

## Tickets
- S1.1-event-batch-shape.md
- S1.2-event-batch-adapter.md
- S1.3-python-reference-signal-loop.md
- S1.4-contract-tests.md

## Exit Criteria
- [x] Event dataclasses can convert into typed batch buffers.
- [x] A Python reference loop exists for the simple signal/action semantics.
- [x] Tests pass without building Cython.

## Working Notes
- 2026-06-12: Implemented typed event batches, market-event adapter, Python
  reference quoteable-spread loop, and no-Cython contract tests.
- 2026-06-12: Validation passed:
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_event_batch`
  and `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`.
