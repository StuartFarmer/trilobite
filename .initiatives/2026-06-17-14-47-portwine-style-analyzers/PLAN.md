# Plan: Portwine-Style HFT Output Analyzers

**Stack**:
Python 3.14 simulator with optional Cython extensions, pytest, uv-backed local commands.
**Created**:
2026-06-17 14:47 Europe/Madrid

## Summary
- Deliverables: 6
- Waves: 3
- Tickets: 11

## Execution Order
1. W1 - Analyzer Skeleton And Core Metrics
2. W2 - Lifecycle And Equity
3. W3 - Docs, Notebook, And Validation

## Links
- `INITIATIVE.md`
- `REPORT.md`
- `deliverables/DELIVERABLES.md`
- `waves/todo/`
- `tasks/todo/`

## Notes
- This plan follows the Portwine analyzer style but adapts the primary method to `analyze(actions, responses)`.
- The simulator output contract is not part of this initiative.
- Analyzers return plain dictionaries/lists and keep any market context in analyzer configuration.
