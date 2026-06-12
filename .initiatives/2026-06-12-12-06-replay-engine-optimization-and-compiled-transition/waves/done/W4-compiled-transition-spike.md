# W4: Compiled Transition Spike

**Status**: DONE
**Entry**:
Engine contract and parity harness exist.
**Exit**:
Rust/PyO3 transition path is proven with a small parity scenario or deferred with concrete blockers.
**Parallelization**:
Sequential (1 owner): scaffold/evaluate binding, implement minimal path, run parity, document decision.
**Deliverables**:
D4, D5

## Tickets
- S4.1-rust-pyo3-layout-spike.md
- S4.2-minimal-compiled-engine-path.md
- S4.3-compiled-parity-check.md
- S4.4-transition-decision-record.md

## Exit Criteria
- [x] Binding layout and build command are known.
- [x] At least one parity fixture runs through compiled code, or blocker is documented.
- [x] Transition decision record is added.

## Working Notes
- 2026-06-12: Started W4 execution. Local cargo is available. PyO3 0.27.2 is
  present in the local Cargo registry. `maturin` is not installed, so Python
  import parity may require either installing maturin later or adding another
  extension build path.
- 2026-06-12: Added `crates/trilobite_sim_compiled/`, a minimal PyO3-compatible
  Rust crate with pure-market set/trade/snapshot core logic.
- 2026-06-12: Validated Rust-only golden-equivalent scenario with
  `cargo test --offline`.
- 2026-06-12: Python compiled backend parity remains skipped until a Python
  extension build/install path is added. This blocker is documented in
  `docs/replay_engine_transition.md`.
