---
id: S-0001/GOALS
type: goals
title: Canonical LOB replay validation goals
description: Study-level goals and non-goals for the canonical replay validation study.
study_id: S-0001
status: active
---

# Goals

## Primary Goal

Produce reproducible scientific evidence about whether Trilobite replay obeys
LOB mechanics and can be used as a canonical replay simulator within explicit
model assumptions.

## Evidence Goals

- Compare Trilobite fills and book states against an independent LOB oracle.
- Check Python/Cython backend parity.
- Demonstrate and caveat L2 synthetic queue assumptions.
- Prove that lean output ledgers are sufficient for downstream reconstruction.
- Preserve critique and conclusion boundaries before promoting claims.

## Non-Goals

- Do not claim exact exchange fill truth from aggregate L2 data alone.
- Do not optimize strategy performance.
- Do not add strategy logic as evidence of simulator correctness.
- Do not replace the simulator implementation during the first oracle
  experiment unless evidence exposes a bug that must be repaired before
  proceeding.
