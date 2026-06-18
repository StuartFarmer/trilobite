# trilobite

Can he make a fast HFT backtester?

## Replay Backend Policy

The product replay path is Cython-first:

```python
from trilobite_sim.book import QueueConfig
from trilobite_sim.replay import run_strategy_loop

output = run_strategy_loop(
    market_events,
    strategy=strategy,
    backend="auto",
    config=QueueConfig(placement_ahead_fraction=0.5),
)
```

Backend modes:

- `backend="auto"`: use the typed Cython replay backend when it is built, then
  fall back to the Python reference backend if Cython is unavailable.
- `backend="cython"`: require the typed Cython replay backend and raise if it is
  unavailable.
- `backend="python"`: use the Python reference backend explicitly for debugging
  and parity work.
- `engine=<backend instance>`: inject a constructed backend for tests or
  advanced control.

`run_replay(..., book=MarketReplayBook(...))` remains a low-level Python
reference path. New product examples should use `run_strategy_loop` with
backend selection.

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

## Output Analyzers

Derived reports use Portwine-style analyzer classes with a direct
`analyze(actions, responses)` call shape:

```python
from trilobite_sim.analyzers import (
    EquityAnalyzer,
    FillMetricsAnalyzer,
    InventoryAnalyzer,
    OrderLifecycleAnalyzer,
)

inventory = InventoryAnalyzer().analyze(output.actions, output.responses)
fills = FillMetricsAnalyzer().analyze(output.actions, output.responses)
orders = OrderLifecycleAnalyzer().analyze(output.actions, output.responses)
```

The simulator still returns only `strategy_actions` and `exchange_responses`.
Analyzers derive reports after the run and do not alter run output. Any analyzer
that needs input market context receives it explicitly:

```python
equity = EquityAnalyzer(market_events).analyze(output.actions, output.responses)
```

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
