# Plan: Market Replay Simulator POC

**Stack**: Python POC with pytest-focused validation; current repo has no package metadata yet.
**Created**: 2026-06-12 10:38

## Summary
- Deliverables: 6
- Waves: 3
- Tickets: 11

## Execution Order
1. W1: Core Model And Queue Mechanics
2. W2: Replay Loop And Strategy Hook
3. W3: Adapters And Runnable Example

## Links
- `INITIATIVE.md`
- `REPORT.md`
- `deliverables/DELIVERABLES.md`
- `waves/todo/`
- `tasks/todo/`

## Notes

The plan intentionally proves queue mechanics before file adapters and before any compiled optimization. The most important early tests are the exact queue snapshots around insertion, same-price adds, reductions, trades, and partial fills.
