# W2: Python Replay Output Migration

**Status**: DONE
**Entry**:
W1 output primitives and serializers are available.
**Exit**:
Python replay runners return lean simulation output rows, and Python tests no longer depend on public `ReplayResult.actions` / `ReplayResult.fills`.
**Parallelization**:
Sequential shared hotspot: replay runner changes must land before dependent test migrations.
**Deliverables**:
D3

## Tickets
- S2.1-runner-output-builder.md
- S2.2-strategy-loop-migration.md
- S2.3-replay-loop-test-migration.md
- S2.4-market-making-output-migration.md

## Exit Criteria
- [x] `run_strategy_loop` emits strategy action rows and exchange response rows only.
- [x] `run_replay` behavior is migrated or explicitly aligned with the same output contract.
- [x] Existing Python behavior can be reconstructed from responses where tests need it.
- [x] The repo-data market-making integration no longer treats accounting or summary as runner output.

## Progress
- 2026-06-17: Started Python replay output migration.
- 2026-06-17: Migrated `run_replay` and `run_strategy_loop` to `SimulationOutput`.
- 2026-06-17: Migrated examples, strategy-loop tests, replay tests, and notebook integration to derive from rows.
- 2026-06-17: Verified `UV_CACHE_DIR=.uv-cache uv run pytest tests/test_outputs.py tests/test_replay_loop.py tests/test_strategy_loop.py tests/test_notebook_market_making_integration.py tests/test_cython_strategy.py -q` passes with 36 passed, 2 skipped.
