# W1: Build And Import

**Status**: DONE
**Entry**:
Minimal Rust crate exists and `cargo test --offline` passes, but Python import parity is skipped.
**Exit**:
The extension build/import path is known and the compiled backend can either import in Python or has a documented blocker with exact next action.
**Parallelization**:
Sequential (1 owner): build tooling decision first, then Python import smoke, then docs.
**Deliverables**:
D1

## Tickets
- S1.1-build-tooling-decision.md
- S1.2-extension-import-smoke.md
- S1.3-build-docs.md

## Exit Criteria
- [x] Rust unit tests pass.
- [x] Extension import command is documented.
- [x] If import remains blocked, blocker and approval/dependency need are explicit.

## Working Notes
- 2026-06-12: Started W1 execution.
- 2026-06-12: `cargo test --offline` passes.
- 2026-06-12: Built extension wheel with `uvx maturin build` using the
  `extension-module` Cargo feature and installed it into `.python-extensions`.
- 2026-06-12: Import smoke passes with `PYTHONPATH=.python-extensions`.
- 2026-06-12: Backend contract test now imports the compiled module but fails
  on constructor shape. That is W2 scope.
