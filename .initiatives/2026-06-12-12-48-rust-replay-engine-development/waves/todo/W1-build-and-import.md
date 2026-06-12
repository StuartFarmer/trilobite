# W1: Build And Import

**Status**: TODO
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
- [ ] Rust unit tests pass.
- [ ] Extension import command is documented.
- [ ] If import remains blocked, blocker and approval/dependency need are explicit.
