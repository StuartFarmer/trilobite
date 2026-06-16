# trilobite

Can he make a fast HFT backtester?

## Developer Workflow

Build the Cython backend:

```bash
scripts/build_cython.sh
```

Run the full Python + Cython test suite with branch coverage:

```bash
scripts/test_full_coverage.sh
```

Run reproducible Python vs Cython performance benchmarks:

```bash
scripts/run_reproducible_perf.sh
```

Benchmark outputs are JSON files under `benchmarks/results/` by default.
