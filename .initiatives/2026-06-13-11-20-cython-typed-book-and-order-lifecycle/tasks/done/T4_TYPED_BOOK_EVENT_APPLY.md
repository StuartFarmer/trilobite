# T4: Typed Book Event Apply

## Status

Complete

## Goal

Apply book-level market-data events to the typed book store.

## Scope

- Handle set/update behavior.
- Handle delete behavior.
- Keep current event batch interfaces stable.

## Acceptance

- Typed book snapshots match expected state after event streams.

## Result

`CythonTypedBook.apply_book_event()` and `apply_book_values()` now apply set/delete rows to typed bid/ask side books.
