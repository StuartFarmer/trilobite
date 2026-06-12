# W2: Contract Surface

**Status**: DONE
**Entry**:
Compiled module import path is available or its wrapper strategy is known.
**Exit**:
`CompiledReplayEngine` exposes the backend contract and passes the pure-market fixture through Python parity.
**Parallelization**:
2 parallel tracks: Track A = PyO3/wrapper API surface, Track B = pure-market fixture mapping; then a parity join ticket.
**Deliverables**:
D2

## Tickets
- S2.1-config-and-constructor.md
- S2.2-market-event-methods.md
- S2.3-pure-market-contract-parity.md

## Exit Criteria
- [x] `CompiledReplayEngine` has contract-compatible methods.
- [x] Pure-market fixture passes through `tests.test_engine_backend_contract`.
- [x] Python backend remains green.

## Working Notes
- 2026-06-12: Started W2 execution.
- 2026-06-12: Added PyO3 constructor, `supported_fixture_names`,
  `apply_market_event`, `apply_order_action`, and contract-compatible snapshot
  surface for the pure-market compiled path.
- 2026-06-12: Backend contract test passes with compiled module import:
  2 test methods OK, 2 mixed-fixture subtests skipped for unsupported compiled
  behavior.
