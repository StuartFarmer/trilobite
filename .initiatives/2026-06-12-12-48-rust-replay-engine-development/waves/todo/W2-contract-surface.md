# W2: Contract Surface

**Status**: TODO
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
- [ ] `CompiledReplayEngine` has contract-compatible methods.
- [ ] Pure-market fixture passes through `tests.test_engine_backend_contract`.
- [ ] Python backend remains green.
