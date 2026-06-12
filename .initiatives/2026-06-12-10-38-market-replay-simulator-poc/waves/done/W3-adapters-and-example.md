# W3: Adapters And Runnable Example

**Status**: DONE
**Entry**:
Replay loop works against canonical in-memory events.
**Exit**:
Provided example files parse into canonical events, merge chronologically, and drive a small runnable POC example.
**Parallelization**:
2 parallel tracks: Track A = adapters and merge iterator, Track B = documentation/example skeleton; then a final integration check.
**Deliverables**:
D5, D6

## Tickets
- S3.1-example-file-adapters.md
- S3.2-merge-iterator.md
- S3.3-runnable-example.md
- S3.4-poc-documentation.md

## Exit Criteria
- [x] Adapter tests cover sample JSONL and CSV rows.
- [x] Merge tests cover empty streams, ties, and non-overlapping timestamp ranges.
- [x] `examples/replay_poc.py` demonstrates the strategy loop clearly.

## Working Notes
- 2026-06-12: Started W3 execution.
- 2026-06-12: Completed JSONL/CSV adapters, chronological merge iterator,
  runnable POC example, and POC architecture documentation.
- 2026-06-12: Validated W3 with
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`.
