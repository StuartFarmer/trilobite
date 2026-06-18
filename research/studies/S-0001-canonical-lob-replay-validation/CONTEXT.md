---
id: S-0001
type: study
tag: canonical-lob-replay-validation
title: Canonical LOB replay validation
description: Validate whether Trilobite replay can be used as a canonical limit-order-book replay simulator within explicitly modeled assumptions.
status: active
---

# S-0001 - Canonical LOB Replay Validation

## Question

Can Trilobite's replay/backtester be treated as a canonical LOB replay
simulator, meaning it executes orders and produces fills according to valid
limit-order-book mechanics, with explicit modeled assumptions for the parts not
observable from replay data?

## Research Object

The research object is the Trilobite replay stack:

- Python replay book and synthetic queue model.
- Cython replay backends.
- Strategy action and exchange response output ledgers.
- Existing golden replay and lifecycle fixtures.

## Trust Boundary

This study can prove exact mechanics only for event streams where the true queue
and order identities are known or generated. For aggregate L2 replay, the study
can validate deterministic model consistency under declared queue assumptions;
it cannot prove exact historical exchange fills without L3 order-level data.

## Approved Initial Entry Point

E-0001 / P-0001: independent LOB oracle validation.

This entry point comes first because downstream backend parity, L2 queue
assumption tests, and canonical replay claims all depend on the simulator
obeying core LOB mechanics in exact deterministic cases.

## Current Status

The study has been created and E-0001 is instantiated. No study-level claim has
been accepted or promoted yet.
