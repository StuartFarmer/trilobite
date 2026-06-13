# T11: Market Order Execution

## Goal

Execute market orders in the compiled backend.

## Scope

- Consume opposite-side best levels.
- Emit maker-price fills.
- Support partial fills when book liquidity is insufficient.

## Acceptance

- Compiled market-order fills match Python reference fixtures.

