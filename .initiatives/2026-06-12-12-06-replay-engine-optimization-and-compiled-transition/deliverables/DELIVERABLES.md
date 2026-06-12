# Deliverables

## D1: Benchmark And Golden Parity Baseline
**Outcome**:
The repo has benchmark cases and golden replay fixtures that define current
engine behavior before more invasive optimization.
**Demo**:
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_golden_replay
PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 1000000
```
**Acceptance Checks**:
- [x] Golden fixtures cover pure book updates, strategy-order promotion, reductions, and maker fills.
- [x] Benchmark output separates pure-market, mixed-queue, and full replay workloads.
- [x] Existing test suite remains green.
**Dependencies**:
None.
**Notes**:
This deliverable makes later optimization measurable and keeps the compiled path tied to explicit semantics.
Implemented by `benchmarks/replay_perf.py`, `tests/test_golden_replay.py`,
and fixtures under `tests/fixtures/golden_replay/`.

## D2: Pure-Market Python Fast Path
**Outcome**:
Book levels that contain only public market quantity avoid `PriceLevelQueue`
chunk machinery until our strategy order joins that price.
**Demo**:
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests
PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 1000000
```
**Acceptance Checks**:
- [x] Existing public book/replay behavior remains unchanged.
- [x] Pure-market levels apply L2 set/delete and trade consumption through lightweight integer state.
- [x] Levels promote to mixed queue state when our limit order joins.
- [x] Benchmark confirms improved `pure_market_updates` and `full_replay_noop` throughput.
**Dependencies**:
D1.
**Notes**:
This is the highest-impact Python optimization and should remain internal to `MarketReplayBook`/level state.
Implemented in `src/trilobite_sim/book.py` with internal `BookLevelState`.
Validated by the full test suite and W2 benchmark comparison.

## D3: Engine Contract And Backend Parity Harness
**Outcome**:
The simulator has a small backend contract that can run the Python reference
engine and, later, a compiled engine through the same parity fixtures.
**Demo**:
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_engine_backend_contract
```
**Acceptance Checks**:
- [x] The contract covers book events, trade events, limit orders, fills, and snapshots.
- [x] The current Python engine is available through the contract.
- [x] Golden replay fixtures run through the contract.
**Dependencies**:
D1, D2.
**Notes**:
This avoids binding design decisions leaking directly into strategy or adapter code.
Implemented in `src/trilobite_sim/engine.py`, `tests/test_engine_backend_contract.py`,
and `docs/replay_engine_transition.md`.

## D4: Compiled Backend Feasibility Spike
**Outcome**:
A narrow Rust/PyO3 feasibility spike exists or is explicitly deferred with
documented blockers, focused on binding shape and parity mechanics rather than a full rewrite.
**Demo**:
```bash
# command to be finalized by the spike, e.g.
cargo test
PYTHONPATH=src python3 -m unittest tests.test_engine_backend_contract
```
**Acceptance Checks**:
- [x] Rust/PyO3 package layout is proposed or scaffolded.
- [x] Binding overhead risks are documented.
- [x] At least one golden scenario is run through the compiled path, or blockers are captured.
**Dependencies**:
D3.
**Notes**:
The spike should prove direction, not productionize the compiled engine.
Implemented as `crates/trilobite_sim_compiled/`. Rust-only validation passes
one golden-equivalent pure-market scenario. Python extension import parity is
blocked on adding a build/install path such as maturin.

## D5: Transition Decision Record
**Outcome**:
The repo documents the chosen transition strategy from Python reference to compiled engine.
**Demo**:
```bash
sed -n '1,220p' docs/replay_engine_transition.md
```
**Acceptance Checks**:
- [x] Documents why the pure-market fast path exists.
- [x] Documents the engine contract and parity requirements.
- [x] Documents when compiled code should become the production path.
**Dependencies**:
D1-D4.
**Notes**:
This should keep future work from drifting into an untested rewrite.
Implemented in `docs/replay_engine_transition.md`.
