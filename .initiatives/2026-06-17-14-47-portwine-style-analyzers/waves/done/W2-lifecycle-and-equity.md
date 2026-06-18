# W2: Lifecycle And Equity

**Status**: DONE
**Entry**:
Core analyzer package and response-derived metrics are available.
**Exit**:
Order lifecycle and equity analyzers are implemented with deterministic tests.
**Parallelization**:
2 parallel tracks after W1: Track A = S2.1 -> S2.2 order lifecycle, Track B = S2.3 -> S2.4 equity and market marks.
**Deliverables**:
D3, D4

## Tickets
- S2.1-order-lifecycle-shape.md
- S2.2-order-lifecycle-tests.md
- S2.3-equity-mark-reconstruction.md
- S2.4-equity-analyzer-tests.md

## Exit Criteria
- [x] Order lifecycle report derives from actions/responses only.
- [x] Equity analyzer receives market events through configuration.
- [x] Equity analyzer returns cash, position, mark, inventory value, and equity rows.
- [x] Lifecycle/equity tests pass.

## Progress
- 2026-06-17: Started W2 implementation.
- 2026-06-17: Implemented lifecycle and equity analyzers; `UV_CACHE_DIR=.uv-cache uv run pytest tests/test_analyzers.py tests/test_replay_loop.py -q` passed.
