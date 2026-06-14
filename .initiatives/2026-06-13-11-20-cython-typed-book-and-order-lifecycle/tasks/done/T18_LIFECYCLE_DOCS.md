# T18: Lifecycle Docs

## Status

Complete

## Goal

Document lifecycle semantics and integration guidance.

## Scope

- Explain market-order fills.
- Explain cancel, reduce, and replace behavior.
- Explain backend choice and current limitations.

## Acceptance

- Docs are sufficient for strategy-loop integration without reading Cython internals.

## Result

Added `docs/cython_lifecycle_backend.md` and updated `docs/cython_queue_backend.md` with current surfaces and remaining gaps.
