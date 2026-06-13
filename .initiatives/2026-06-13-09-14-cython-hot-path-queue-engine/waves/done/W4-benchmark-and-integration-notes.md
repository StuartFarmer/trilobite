# W4: Benchmark And Integration Notes

**Status**: done
**Parallelization**: Sequential

## Goal

Record the performance result, remaining bottlenecks, and integration guidance
for the next strategy-runner step.

## Tickets
- S4.1-performance-report.md
- S4.2-integration-doc-update.md
- S4.3-final-validation.md

## Exit Criteria
- Benchmark numbers are captured in the initiative.
- Docs explain which path is reference, compatibility, and hot path.
- Full relevant test suite passes.

## Validation
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 100000`
