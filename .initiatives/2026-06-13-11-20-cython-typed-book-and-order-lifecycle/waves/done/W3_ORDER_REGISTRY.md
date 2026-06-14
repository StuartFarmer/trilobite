# W3: Compiled Order Registry

## Status

Complete

## Objective

Track user order lifecycle state in the compiled backend.

## Tickets

- `T7_ORDER_RECORD_AND_STATUS.md`
- `T8_ORDER_ID_INDEX.md`
- `T9_FILL_STATE_UPDATES.md`

## Result

Added `CythonOrderRegistry`, a typed C++ map keyed by user `order_id`. It tracks side, price, original quantity, remaining quantity, accepted timestamp, and lifecycle status.

Duplicate order ids are rejected. Fill updates move orders from open to partial to filled. Cancel marks active orders cancelled and prevents later fill updates.

## Validation

- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_order_registry`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
