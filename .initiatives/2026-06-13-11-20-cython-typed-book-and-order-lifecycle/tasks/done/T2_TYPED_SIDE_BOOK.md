# T2: Typed Side Book

## Status

Complete

## Goal

Implement a typed side-book container for bids and asks.

## Scope

- Support sparse price levels.
- Support insert, lookup, update, delete, and best-price retrieval.
- Start with a conservative ordered C++ structure before considering dense price ladders.

## Acceptance

- Unit tests cover bid and ask ordering.
- Best bid and best ask are deterministic after mixed updates.

## Result

Added `CythonTypedSideBook` using `libcpp.map`. It supports sparse prices, insert/update, lookup, delete, clearing, length, best-price lookup, and ordered snapshots.
