# W1: Output Contract And Serializers

**Status**: DONE
**Entry**:
Current replay returns `ReplayResult(actions, fills)` and output dataclasses do not exist.
**Exit**:
Lean output primitives and serializers exist with focused unit coverage.
**Parallelization**:
Sequential (1 owner): primitives first, serializers second, tests third.
**Deliverables**:
D1, D2

## Tickets
- S1.1-output-primitives.md
- S1.2-action-serialization.md
- S1.3-response-serialization.md
- S1.4-output-contract-tests.md

## Exit Criteria
- [x] The lean output row dataclasses exist and expose no extra fields.
- [x] All current action classes serialize into the agreed action row schema.
- [x] Ack and fill responses serialize into the agreed response row schema.
- [x] Focused unit tests pass.

## Progress
- 2026-06-17: Started local W1 execution.
- 2026-06-17: Added `src/trilobite_sim/outputs.py` and `tests/test_outputs.py`.
- 2026-06-17: Verified `UV_CACHE_DIR=.uv-cache uv run pytest tests/test_outputs.py -q` passes with 6 tests.
