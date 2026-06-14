# T11: Market Order Execution

## Status

Complete

## Goal

Execute market orders in the compiled backend.

## Scope

- Consume opposite-side best levels.
- Emit maker-price fills.
- Support partial fills when book liquidity is insufficient.

## Acceptance

- Compiled market-order fills match Python reference fixtures.

## Result

Implemented market-order sweeping in object and batch paths. Partial fills and empty-book behavior are covered.
