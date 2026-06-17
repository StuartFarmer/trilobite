# W2: Python Replay Output Migration

**Status**: TODO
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
- [ ] `run_strategy_loop` emits strategy action rows and exchange response rows only.
- [ ] `run_replay` behavior is migrated or explicitly aligned with the same output contract.
- [ ] Existing Python behavior can be reconstructed from responses where tests need it.
- [ ] The repo-data market-making integration no longer treats accounting or summary as runner output.
