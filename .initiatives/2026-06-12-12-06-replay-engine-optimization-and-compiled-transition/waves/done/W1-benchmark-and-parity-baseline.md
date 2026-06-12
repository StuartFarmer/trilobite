# W1: Benchmark And Parity Baseline

**Status**: DONE
**Entry**:
Current simulator and benchmark script exist; latest full test suite is green.
**Exit**:
Golden replay fixtures and expanded benchmark cases define behavior and performance before optimization.
**Parallelization**:
2 parallel tracks: Track A = benchmark refinement, Track B = golden fixtures; then S1.3 joins them in validation.
**Deliverables**:
D1

## Tickets
- S1.1-benchmark-workloads.md
- S1.2-golden-replay-fixtures.md
- S1.3-baseline-validation.md

## Exit Criteria
- [x] Benchmark distinguishes pure-market, promotion, mixed-queue, and full replay paths.
- [x] Golden fixtures assert expected fills and final snapshots.
- [x] Baseline results are recorded in initiative working notes.

## Working Notes
- 2026-06-12: Started W1 execution.
- 2026-06-12: Added expanded benchmark cases for pure market updates,
  promotion, mixed queue reductions, full replay, merge, parsing, and trade
  paths.
- 2026-06-12: Added golden replay fixtures for pure-market trade, promotion
  plus maker fill, and optimistic reduction plus maker fill.
- 2026-06-12: Baseline validation passed:
  `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
  -> 43 tests passing.
- 2026-06-12: Baseline benchmark with
  `PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 1000000`:
  pure_market_updates 1,575,164/s; trade_misses 4,966,104/s;
  trade_consumes_market 2,083,818/s; promote_levels 503,863/s;
  mixed_queue_reductions 1,494,040/s; full_replay_noop 1,466,483/s;
  merge_streams 4,409,301/s; parse_sample_files 440,800/s.
