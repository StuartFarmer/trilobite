# Plan: Lean Simulation Output Contract

**Stack**:
Python 3.14 simulator with optional Cython extensions, pytest, uv-backed local commands.
**Created**:
2026-06-17 13:14 Europe/Madrid

## Summary
- Deliverables: 6
- Waves: 3
- Tickets: 12

## Execution Order
1. W1 - Output Contract And Serializers
2. W2 - Python Replay Output Migration
3. W3 - Cython Parity, Docs, And Validation

## Links
- `INITIATIVE.md`
- `REPORT.md`
- `deliverables/DELIVERABLES.md`
- `waves/todo/`
- `tasks/todo/`

## Notes
- This plan intentionally excludes analyzer design and implementation.
- The simulator output target is only `strategy_actions` plus `exchange_responses`.
- The static input market event source remains outside runner outputs.
- Any accounting or summary used in tests should be derived locally from rows, not returned by the runner.
