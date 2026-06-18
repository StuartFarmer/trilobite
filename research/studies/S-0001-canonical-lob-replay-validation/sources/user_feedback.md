---
id: S-0001/SRC-user-feedback
type: source_note
title: User feedback and approval
description: User-provided objective, workflow approval, and source assumptions for this study.
study_id: S-0001
status: active
---

# User Feedback

The user requested a `research-orchestrator` study to test and prove that the
Trilobite backtester/replay fills and executes orders in the way a limit order
book does, excluding unsupported overclaims from the L3 book simulator boundary,
and to determine whether it can be used as a canonical replay simulator with
explicit modeled assumptions.

The user approved the proposed workflow map and initial experiment with:

```text
proceed
```

No external data source was provided for this first experiment. E-0001 therefore
uses generated deterministic event streams where exact LOB truth can be known.
