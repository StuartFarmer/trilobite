---
id: S-0001/E-0005/PLAN
type: experiment_plan
title: E-0005 scope critique and canonicality conclusion plan
study_id: S-0001
experiment_id: E-0005
status: done
---

# E-0005 Plan - Scope Critique And Canonicality Conclusion

## Test Design

E-0005 is a terminal synthesis gate. It does not add a new matching-engine
scenario. Instead, it compiles the prior structured results into a single
evidence matrix, checks whether every required support gate passed, and records
the strongest claim that can be justified without overstating historical
exchange-fill truth.

## Support Criteria

- E-0001, E-0002, E-0003, and E-0004 all have `status: supported`.
- Each result has an explicit caveat boundary.
- The proposed canonicality claim preserves the distinction between:
  - exact replay of deterministic LOB mechanics under modeled assumptions; and
  - exact historical exchange-fill reconstruction from insufficient L2 data.
- Human review is required before any claim is accepted or promoted.

## Dismissal Criteria

- Any prior result is missing or unsupported.
- The synthesis promotes exact historical exchange-fill correctness from L2
  data.
- The conclusion removes or hides the modeled-assumption caveats.

## Validation

The terminal notebook writes
`artifacts/canonicality_synthesis_summary.json`; the report and critique records
are checked for the explicit review gate and unsupported-scope caveats.
