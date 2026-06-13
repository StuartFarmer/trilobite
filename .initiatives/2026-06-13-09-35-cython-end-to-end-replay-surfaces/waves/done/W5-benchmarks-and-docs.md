# W5: Benchmarks And Docs

**Status**: done
**Parallelization**: Sequential

## Goal

Expose and document the end-to-end typed replay lane.

## Tickets
- S5.1-end-to-end-benchmark-case.md
- S5.2-cython-replay-loop-doc.md
- S5.3-final-validation.md

## Exit Criteria
- Benchmark suite includes the end-to-end typed loop.
- Docs explain when to use Python object, Cython compatibility, queue batch, and
  end-to-end typed replay.
- Relevant tests and benchmark smoke pass.

## Validation
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`
- `PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 100000`
