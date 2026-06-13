# Deliverables

## D1: Typed Cython Event Batch Contract
**Outcome**:
A minimal typed market-event batch shape exists for Cython replay experiments,
with Python adapters from existing `BookLevelEvent` and `TradeEvent` objects.
**Demo**:
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_event_batch
```
**Acceptance Checks**:
- [x] Batch fields cover timestamp, event kind, side, price, and quantity.
- [x] Python dataclass events can be converted into the batch shape deterministically.
- [x] The contract is documented enough to map to future packed event files.
**Dependencies**:
None.
**Notes**:
Use standard-library arrays or memoryview-compatible buffers first. Avoid making
NumPy a dependency for this milestone.
Implemented with `CythonEventBatch`, `market_events_to_cython_batch(...)`, and a
Python reference quoteable-spread loop.

## D2: Cython-Owned Market Replay Signal Loop
**Outcome**:
The Cython extension can run a compiled loop over typed event batches and emit
compact deterministic signal/action rows for a simple strategy kernel.
**Demo**:
```bash
cd cython
UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace
PYTHONPATH=../src:. PYTHONDONTWRITEBYTECODE=1 python3 -m unittest ../tests/test_cython_typed_replay.py
```
**Acceptance Checks**:
- [x] The loop processes a batch without per-event Python callbacks.
- [x] The first strategy kernel can observe bid/ask state and emit compact action rows.
- [x] Results are deterministic across repeated runs.
**Dependencies**:
D1.
**Notes**:
This is not a full queue simulator. It is the first Cython replay-loop boundary.
Implemented as `trilobite_sim_cython.typed_replay.run_quoteable_spread_loop(...)`.

## D3: Python Parity And Optional-Extension Tests
**Outcome**:
The typed Cython loop has fixture-backed parity against an equivalent Python
reference function, while the default suite still passes when Cython is absent.
**Demo**:
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_typed_replay
```
**Acceptance Checks**:
- [x] Cython-specific tests skip cleanly when the extension is unbuilt.
- [x] Built-extension tests compare Cython output to Python reference output.
- [x] Existing replay/book tests remain unchanged and green.
**Dependencies**:
D1, D2.
**Notes**:
Correctness parity is required before benchmark interpretation.
Implemented with `tests/test_cython_typed_replay.py` plus the default
no-extension suite path.

## D4: Cython Benchmark Path
**Outcome**:
Benchmarks separate Python object-loop costs, typed batch construction costs,
and compiled Cython loop costs.
**Demo**:
```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 1000000
```
**Acceptance Checks**:
- [x] Benchmarks include Python reference and Cython typed-loop cases.
- [x] Benchmark output remains usable without the Cython extension.
- [x] Results are documented with the boundary they actually measure.
**Dependencies**:
D2, D3.
**Notes**:
Do not treat data construction time and compiled loop time as the same metric.
Implemented with `event_batch_build`, `python_typed_reference`, and
`cython_typed_loop` benchmark cases.

## D5: Cython Strategy Authoring Handoff
**Outcome**:
The repo documents the supported Cython strategy shape, build/test commands,
known limitations, and next decision point for queue mechanics.
**Demo**:
```bash
sed -n '1,260p' docs/cython_strategy_path.md
```
**Acceptance Checks**:
- [x] Docs explain the typed batch contract and compiled-loop boundary.
- [x] Docs state that full queue simulation is not included yet.
- [x] Docs identify the next decision: keep Cython as strategy kernel lane or port queue state.
**Dependencies**:
D1-D4.
**Notes**:
The handoff should help a Python strategy author understand what they can write
today and what is still experimental.
Implemented in `docs/cython_strategy_path.md` and summarized in
`docs/compiled_strategy_options.md`.
