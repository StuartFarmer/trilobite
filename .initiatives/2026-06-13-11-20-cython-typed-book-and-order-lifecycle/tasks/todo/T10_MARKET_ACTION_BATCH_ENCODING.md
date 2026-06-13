# T10: Market Action Batch Encoding

## Goal

Ensure market-order actions are represented in typed action batches.

## Scope

- Confirm existing action constants are sufficient.
- Add missing adapter coverage.
- Add tests for materializing market actions.

## Acceptance

- Market actions round-trip through Python-to-Cython adapters.

