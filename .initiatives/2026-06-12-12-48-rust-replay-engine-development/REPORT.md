# Analysis Report: Rust Replay Engine Development

## Executive Summary
- The first blocker is not Rust logic; it is making the PyO3 module importable from Python so the existing contract test stops skipping.
- The Rust core currently models only pure market quantity, while Python parity fixtures require promotion, mixed queue chunks, maker fills, and reduction policy.
- The backend contract currently passes Python dataclass objects to backend methods, so PyO3 must either extract those objects or a Python adapter must translate them.
- Performance work should come after parity because Python/Rust boundary design can dominate microbenchmarks.

## Findings

### 1. Python import parity is still blocked by extension build tooling
- Evidence:
  - `tests/test_engine_backend_contract.py` imports `trilobite_sim_compiled` and skips if import fails.
  - `docs/replay_engine_transition.md` records that `maturin` is not installed and Python import parity is not wired.
  - `crates/trilobite_sim_compiled/Cargo.toml` defines a `cdylib`/`rlib` crate but the root `pyproject.toml` has no build-system configuration for the extension.
  - The prior spike removed PyO3's `extension-module` feature so `cargo test --offline` links locally.
- Impact:
  - The compiled backend cannot participate in the Python parity harness.
  - Rust can drift independently from the actual backtesting contract.
- Recommendation:
  - Establish a local extension build path first, likely with `maturin develop` or an equivalent documented command.
  - Keep `cargo test --offline` as the Rust unit path and add a separate extension-build path for Python parity.
- Risk:
  - Installing or adding maturin may require network access or user approval.
  - PyO3 feature flags may need different settings for Rust unit tests versus extension builds.

### 2. Rust semantics are far behind the Python reference
- Evidence:
  - `crates/trilobite_sim_compiled/src/lib.rs` stores `bids` and `asks` as `HashMap<u64, u64>`.
  - The only Rust test is `pure_market_trade_matches_golden_scenario`.
  - Golden fixtures include `promotion_maker_fill.json` and `reduction_then_fill.json`, which require strategy limit orders, queue placement, reductions, fills, and snapshots with `us` chunks.
  - Python reference behavior lives in `src/trilobite_sim/book.py` and `src/trilobite_sim/queue.py`.
- Impact:
  - Rust cannot replace or even meaningfully benchmark the hot path for strategy-order simulation yet.
  - Passing pure-market logic alone proves the easy case but not the hard queue mechanics.
- Recommendation:
  - Port the Python state shape in stages: pure level, mixed `PriceLevelQueue`, limit-order promotion, trade consumption/fills, then reduction policy.
  - Add Rust unit tests mirroring each golden fixture before exposing broad Python parity.
- Risk:
  - Queue behavior can drift if Rust reimplements semantics from memory instead of from fixtures.

### 3. The PyO3 API shape is currently incomplete for the backend contract
- Evidence:
  - `CompiledReplayEngine` only exposes `new()` and `snapshot(&self, side: &str, price: u64)`.
  - `ReplayEngineBackend` requires `apply_market_event(event)`, `apply_order_action(action)`, and `snapshot(side, price)`.
  - The Python contract test passes Python `BookLevelEvent`, `TradeEvent`, and `LimitOrderAction` dataclass instances to backend methods.
- Impact:
  - Even if the extension imports, it will fail the backend contract until it can accept or adapt Python event/action objects.
  - Direct PyO3 extraction from Python dataclasses may be brittle if event class internals change.
- Recommendation:
  - Introduce a thin Python wrapper around the PyO3 core if that keeps extraction simple and preserves the `ReplayEngineBackend` contract.
  - Alternatively implement PyO3 methods that inspect object attributes by name, matching the current dataclasses.
- Risk:
  - A wrapper adds Python overhead, but it is acceptable for parity and can be replaced with batched typed calls later.

### 4. Performance cannot be interpreted until call granularity is decided
- Evidence:
  - `benchmarks/replay_perf.py` currently benchmarks the Python `MarketReplayBook` and fixture paths.
  - The compiled crate has no benchmark and no Python extension call path.
  - The backend contract is per-event, which may be too fine-grained for peak throughput once crossing Python/Rust.
- Impact:
  - A Rust core may look fast in Rust unit tests but underperform through per-event Python bindings.
  - Without compiled benchmark cases, there is no defensible speedup claim.
- Recommendation:
  - Add compiled backend benchmark only after fixture parity starts passing.
  - Measure both per-event contract calls and a batched replay API before deciding production integration.
- Risk:
  - Premature optimization may distort the clean contract before semantics are stable.

### 5. The repo lacks a root Rust workspace decision
- Evidence:
  - `crates/trilobite_sim_compiled/Cargo.toml` exists, but there is no root `Cargo.toml`.
  - Commands currently run from inside the crate.
  - `.gitignore` ignores `target/` and `crates/*/target/`.
- Impact:
  - As Rust code grows, command discovery and multi-crate management may become inconsistent.
  - CI or developer docs will need explicit paths unless a workspace is added.
- Recommendation:
  - Keep the single-crate layout for now, but document commands and decide on a root workspace before adding more crates.
- Risk:
  - Adding a workspace too early can create metadata churn without benefit.

## Quick Wins
- Add a documented local build/import path for `trilobite_sim_compiled`.
- Add PyO3 methods or a Python wrapper matching `ReplayEngineBackend`.
- Mirror the three golden fixtures as Rust unit tests.
- Update the transition doc with exact build and parity commands.

## Medium Changes
- Port mixed queue chunks and fill emission from Python to Rust.
- Add compiled backend participation in `tests/test_engine_backend_contract.py`.
- Add compiled benchmark cases to `benchmarks/replay_perf.py`.
- Decide whether to keep per-event calls or add batched replay APIs.

## High-Risk Decisions
- Depending on maturin or another build tool without a reproducible install path.
- Exposing Rust APIs directly to Python dataclass internals before the contract is stable.
- Claiming Rust performance before measuring Python/Rust boundary overhead.

## Guardrails
- Python remains the source of truth.
- Every Rust semantic expansion must be fixture-backed.
- The compiled backend can be optional, but if importable it must pass parity or fail loudly.
- Build tooling changes should be documented and minimally scoped.
- Keep `.external/lobster` as reference-only.
