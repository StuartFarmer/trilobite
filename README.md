# trilobite

Can he make a fast HFT backtester?

## Simulation Output Contract

Replay inputs and run outputs are deliberately separate:

```text
market_events
- input_event_id
- ts_ns
- type
- symbol
- source
- seq
- payload
```

The market event stream is caller-owned input data. Replay runners do not return
or copy it. Each run emits only strategy actions and simulated exchange
responses:

```text
strategy_actions
- action_id
- ts_ns
- trigger
- type
- payload
```

```text
exchange_responses
- response_id
- ts_ns
- type
- payload
```

Accounting, summaries, PnL, order lifecycle reports, and risk metrics are
derived from these rows later. They are not part of the simulator return value.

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
