# W3: Adapters And Runnable Example

**Status**: TODO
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
- [ ] Adapter tests cover sample JSONL and CSV rows.
- [ ] Merge tests cover empty streams, ties, and non-overlapping timestamp ranges.
- [ ] `examples/replay_poc.py` demonstrates the strategy loop clearly.
