# T1: Typed Level Record

## Status

Complete

## Goal

Define the typed Cython representation for a single price level.

## Scope

- Store price, visible market quantity, and queue state.
- Reuse the existing typed queue implementation where possible.
- Avoid Python object fields on the hot path.

## Acceptance

- A level can be constructed, mutated, and inspected from Cython tests.
- No existing public API changes.

## Result

The first typed record is represented by the typed side-book value payload: `long long` visible market quantity keyed by typed price. Queue-bearing level state remains out of W1 and will be introduced when replay wiring requires it.
