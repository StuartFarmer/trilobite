# Initiative: Rust Replay Engine Development

## Stack
- Language: Python reference implementation plus Rust compiled backend spike.
- Package manager: Python has minimal `pyproject.toml`; Rust uses Cargo in `crates/trilobite_sim_compiled/`.
- Test runner: Python `unittest`; Rust `cargo test --offline`.
- Build: Rust crate currently builds with Cargo tests; Python extension build/install path is not wired.
- UI: None.
- CI: No active root CI workflow observed.

## Goal

Develop the Rust replay engine from spike to usable optional backend by making it
importable from Python, then expanding it until it passes golden replay parity
fixtures through the existing backend contract.

## Problem Statement

The repo now has a Python reference replay engine, golden fixtures, a backend
contract, and a minimal Rust/PyO3 crate. The Rust crate proves only a pure-market
set/trade/snapshot path in Rust unit tests. It is not currently importable as
`trilobite_sim_compiled` from Python, so `tests.test_engine_backend_contract`
still skips the compiled backend. It also lacks limit-order insertion, promotion
to mixed queue state, queue chunks, reduction policy, fill emission, and a
compiled benchmark path.

## Success Definition

The initiative succeeds when:

- The Rust backend can be built/installed locally as a Python extension.
- `trilobite_sim_compiled.CompiledReplayEngine` is importable by the existing Python contract test.
- The compiled backend passes the pure-market fixture through Python parity.
- The compiled backend then passes promotion/fill and reduction/fill fixtures, or unsupported gaps are explicitly documented.
- A Rust/Python benchmark path exists to measure compiled backend value after boundary cost.

## Non-Goals
- Replacing the Python reference implementation.
- Implementing adapters, CSV/JSON parsing, or packed event readers in Rust.
- Supporting all strategy actions beyond the current limit-order parity scope.
- Multi-symbol replay.
- Exact L3/MBO reconstruction.

## Constraints
- Python golden fixtures remain the source of truth.
- The compiled backend must match `ReplayEngineBackend` behavior before it is considered usable.
- Existing Python tests should continue to pass.
- Network access may be restricted; prefer cached crates and explicit dependency changes.
- `.external/lobster` remains reference-only and should not become product code by accident.

## Assumptions
- Rust + PyO3 remains the preferred direction.
- A local extension build tool such as `maturin` can either be added as a dev dependency or installed later with approval.
- Per-event Python/Rust calls are acceptable for parity first; batched replay can come after correctness.
- Current fixtures are sufficient to guide the first semantic expansion, but more fixtures may be added before new behavior.

## Risk Posture

Moderate to high. The binding/build path is a tooling risk, and the mixed queue
semantics are subtle. The safe approach is fixture-by-fixture parity with Python
remaining the reference implementation.

## Next Step
Run planning for this initiative.
