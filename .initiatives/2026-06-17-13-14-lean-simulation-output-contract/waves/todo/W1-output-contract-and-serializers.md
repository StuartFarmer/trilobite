# W1: Output Contract And Serializers

**Status**: TODO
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
- [ ] The lean output row dataclasses exist and expose no extra fields.
- [ ] All current action classes serialize into the agreed action row schema.
- [ ] Ack and fill responses serialize into the agreed response row schema.
- [ ] Focused unit tests pass.
