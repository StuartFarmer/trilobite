# T12: Market Order Parity Tests

## Status

Complete

## Goal

Add focused tests for compiled market-order behavior.

## Scope

- Full fill.
- Partial fill.
- Empty book.
- Multi-level sweep.

## Acceptance

- Python and Cython fill batches match expected rows.

## Result

Added parity tests for object and batch market-order execution, including multi-level sweep, resting user maker fill interaction, partial fill, and empty book behavior.
