# Deliverables

## D1: Rust Extension Build And Import Path
**Outcome**:
`trilobite_sim_compiled` has a documented local build/install command and can be imported by Python when the compiled backend is enabled.
**Demo**:
```bash
cd crates/trilobite_sim_compiled
cargo test --offline
# plus chosen extension command, e.g. maturin develop
PYTHONPATH=src python3 -m unittest tests.test_engine_backend_contract
```
**Acceptance Checks**:
- [ ] Rust unit tests still pass.
- [ ] Python can import `trilobite_sim_compiled` through a documented local command.
- [ ] Build requirements and blockers are documented.
**Dependencies**:
None.
**Notes**:
This is the first gate. Without import parity, Rust remains isolated from the backtesting contract.

## D2: Compiled Backend Contract Surface
**Outcome**:
The compiled backend exposes the same contract shape as `PythonReplayEngine`.
**Demo**:
```bash
PYTHONPATH=src python3 -m unittest tests.test_engine_backend_contract
```
**Acceptance Checks**:
- [ ] `CompiledReplayEngine` accepts config construction compatible with the parity harness.
- [ ] `apply_market_event`, `apply_order_action`, and `snapshot` exist.
- [ ] The pure-market fixture passes through Python contract tests.
**Dependencies**:
D1.
**Notes**:
A thin Python wrapper around PyO3 is acceptable if it preserves the backend contract.

## D3: Rust Mixed Queue Semantics
**Outcome**:
Rust implements the queue mechanics needed by current golden fixtures.
**Demo**:
```bash
cd crates/trilobite_sim_compiled
cargo test --offline
PYTHONPATH=src python3 -m unittest tests.test_engine_backend_contract
```
**Acceptance Checks**:
- [ ] Limit-order promotion matches Python reference behavior.
- [ ] Maker fills match golden fixtures.
- [ ] Optimistic reduction policy matches golden fixtures.
**Dependencies**:
D2.
**Notes**:
Fixture parity matters more than internal similarity, but the state shape should remain close to Python for auditability.

## D4: Compiled Backend Benchmark Path
**Outcome**:
Benchmarks can compare Python reference and compiled backend on equivalent workloads.
**Demo**:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 1000000
```
**Acceptance Checks**:
- [ ] Benchmark can include compiled backend when importable.
- [ ] Per-event boundary overhead is measured or explicitly documented.
- [ ] Results are reported without making compiled backend mandatory.
**Dependencies**:
D2, D3.
**Notes**:
Compiled performance should be measured only after correctness is fixture-backed.

## D5: Rust Development Documentation
**Outcome**:
The repo documents how to build, test, validate, and extend the Rust backend.
**Demo**:
```bash
sed -n '1,240p' docs/rust_replay_engine.md
```
**Acceptance Checks**:
- [ ] Commands for Rust tests and Python parity are documented.
- [ ] Backend scope and unsupported behavior are documented.
- [ ] Next-step performance and batching decisions are documented.
**Dependencies**:
D1-D4.
**Notes**:
This should be the handoff document for future compiled engine work.
