# Deliverables

## D1: Typed Fill And Replay Result Batches
- Add primitive fill batch and replay-result batch surfaces.
- Include materialization helpers back to Python `FillEvent` and `OrderAction`.

## D2: Explicit Typed Action Encoding
- Extend typed action encoding beyond limit-only where supported.
- Fail clearly for unsupported action kinds.

## D3: Cython End-To-End Replay Loop
- Add a Cython-owned replay loop for a minimal compiled strategy policy.
- Preserve Python `run_replay` event/action ordering.

## D4: Equality Tests
- Compare Cython typed loop outputs to Python `run_replay` outputs.
- Cover action rows, fill rows, and final snapshots where exposed.

## D5: Benchmarks And Documentation
- Add end-to-end benchmark lines.
- Document reference, compatibility, queue-batch, and full typed-loop lanes.

