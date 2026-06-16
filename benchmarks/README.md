# Replay Benchmarks

The reproducible benchmark path compares the Python reference backend and the
Cython backend on deterministic synthetic workloads.

Build the Cython extensions:

```bash
scripts/build_cython.sh
```

Run the repeatable benchmark suite:

```bash
scripts/run_reproducible_perf.sh
```

Useful knobs:

```bash
EVENTS=100000 REPEATS=7 WARMUPS=2 OUTPUT=benchmarks/results/local.json \
  scripts/run_reproducible_perf.sh
```

The output is JSON with runtime metadata, per-repeat timings, median rate, and
best observed rate for each benchmark case. Generated files under
`benchmarks/results/` are local run artifacts and should not be committed unless
they are intentionally captured as a report.
