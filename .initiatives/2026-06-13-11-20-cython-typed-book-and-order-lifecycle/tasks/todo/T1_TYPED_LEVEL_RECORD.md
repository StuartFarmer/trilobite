# T1: Typed Level Record

## Goal

Define the typed Cython representation for a single price level.

## Scope

- Store price, visible market quantity, and queue state.
- Reuse the existing typed queue implementation where possible.
- Avoid Python object fields on the hot path.

## Acceptance

- A level can be constructed, mutated, and inspected from Cython tests.
- No existing public API changes.

