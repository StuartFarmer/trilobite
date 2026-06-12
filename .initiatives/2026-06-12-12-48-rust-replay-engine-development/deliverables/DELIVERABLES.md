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
- [x] Rust unit tests still pass.
- [x] Python can import `trilobite_sim_compiled` through a documented local command.
- [x] Build requirements and blockers are documented.
**Dependencies**:
None.
**Notes**:
This is the first gate. Without import parity, Rust remains isolated from the backtesting contract.
Implemented with `uvx maturin build`, local `.python-extensions` install, and
`docs/rust_replay_engine.md`. Contract compatibility is deferred to D2.

## D2: Compiled Backend Contract Surface
**Outcome**:
The compiled backend exposes the same contract shape as `PythonReplayEngine`.
**Demo**:
```bash
PYTHONPATH=src python3 -m unittest tests.test_engine_backend_contract
```
**Acceptance Checks**:
- [x] `CompiledReplayEngine` accepts config construction compatible with the parity harness.
- [x] `apply_market_event`, `apply_order_action`, and `snapshot` exist.
- [x] The pure-market fixture passes through Python contract tests.
**Dependencies**:
D1.
**Notes**:
A thin Python wrapper around PyO3 is acceptable if it preserves the backend contract.
Implemented directly in PyO3 for the pure-market path. Mixed fixtures are
explicitly advertised as unsupported until D3.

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
- [x] Limit-order promotion matches Python reference behavior.
- [x] Maker fills match golden fixtures.
- [x] Optimistic reduction policy matches golden fixtures.
**Dependencies**:
D2.
**Notes**:
Fixture parity matters more than internal similarity, but the state shape should remain close to Python for auditability.
Implemented in Rust and validated by Rust golden-equivalent unit tests plus
Python backend contract tests with the compiled extension installed locally.

## D4: Compiled Backend Benchmark Path
**Outcome**:
Benchmarks can compare Python reference and compiled backend on equivalent workloads.
**Demo**:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 1000000
```
**Acceptance Checks**:
- [x] Benchmark can include compiled backend when importable.
- [x] Per-event boundary overhead is measured or explicitly documented.
- [x] Results are reported without making compiled backend mandatory.
**Dependencies**:
D2, D3.
**Notes**:
Compiled performance should be measured only after correctness is fixture-backed.
Implemented in `benchmarks/replay_perf.py`. The benchmark reports compiled cases
when `trilobite_sim_compiled` is importable and prints
`compiled_backend unavailable` otherwise. Per-event PyO3 calls are materially
slower than the optimized Python in-process path, so production Rust should use a
Rust-native replay loop and strategy boundary or batched Python/Rust calls.

## D5: Rust Development Documentation
**Outcome**:
The repo documents how to build, test, validate, and extend the Rust backend.
**Demo**:
```bash
sed -n '1,240p' docs/rust_replay_engine.md
```
**Acceptance Checks**:
- [x] Commands for Rust tests and Python parity are documented.
- [x] Backend scope and unsupported behavior are documented.
- [x] Next-step performance and batching decisions are documented.
**Dependencies**:
D1-D4.
**Notes**:
This should be the handoff document for future compiled engine work.
Implemented in `docs/rust_replay_engine.md` with the companion strategy-lane
note in `docs/compiled_strategy_options.md`.
