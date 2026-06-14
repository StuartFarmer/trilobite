# W4: Market Order Support

## Status

Complete

## Objective

Add compiled market-order execution and taker fill emission.

## Tickets

- `T10_MARKET_ACTION_BATCH_ENCODING.md`
- `T11_MARKET_ORDER_EXECUTION.md`
- `T12_MARKET_ORDER_PARITY_TESTS.md`

## Result

Added market-order support to `CythonReplayEngine.apply_order_action()` and `run_queue_replay_batches()`. Market orders sweep the opposite side, emit taker fills with `maker=False`, and preserve maker fills for crossed resting user queue orders.

The typed action batch format already had `ACTION_MARKET`; this wave verified and used it.

## Validation

- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_backend_contract`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
