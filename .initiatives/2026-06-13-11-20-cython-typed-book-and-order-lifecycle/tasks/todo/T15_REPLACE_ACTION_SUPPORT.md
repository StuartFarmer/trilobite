# T15: Replace Action Support

## Goal

Implement compiled replace behavior with explicit priority rules.

## Scope

- Add or finalize a Python reference replace action if needed.
- Price-changing replace re-enters at the new price.
- Same-price size reduction keeps priority.
- Same-price size increase is either cancel-plus-new or rejected, based on the chosen simulator policy.

## Acceptance

- Replace semantics are documented and parity-tested.

