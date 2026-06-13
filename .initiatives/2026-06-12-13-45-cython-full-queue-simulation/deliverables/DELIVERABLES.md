# Deliverables

## D1: Parallel Cython Backend Contract
**Outcome**:
A separate optional Cython backend surface exists beside `PythonReplayEngine`,
with the same construction and method shape but no replacement of Python
reference modules.
**Demo**:
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_backend_contract
```
**Acceptance Checks**:
- [x] Default Python tests pass without Cython on `PYTHONPATH`.
- [x] Cython backend tests skip cleanly when the extension is not built.
- [x] Cython backend exposes `apply_market_event`, `apply_order_action`, and `snapshot`.
- [x] Python reference files are not replaced or deleted.
**Dependencies**:
None.
**Notes**:
This is explicitly a parallel backend lane. Integration is opt-in and
fixture-gated.
Implemented as `trilobite_sim_cython.queue_backend.CythonReplayEngine`.

## D2: Cython Price-Level Queue Parity
**Outcome**:
Cython implements the `PriceLevelQueue` mechanics required by current Python
queue tests: chunk placement, market appends, reductions, trade consumption,
fills, and snapshots.
**Demo**:
```bash
cd cython
UV_CACHE_DIR=../.uv-cache uv run --with cython --with setuptools python setup.py build_ext --inplace
PYTHONPATH=../src:. PYTHONDONTWRITEBYTECODE=1 python3 -m unittest ../tests/test_cython_queue.py
```
**Acceptance Checks**:
- [x] Insert placement matches Python for ahead fractions 0.0, 0.5/0.75, and 1.0.
- [x] Public reductions match pessimistic, optimistic, and split policies.
- [x] Trades consume front-first and emit maker fills for our chunks.
- [x] Snapshots match Python chunk rows exactly.
**Dependencies**:
D1.
**Notes**:
Parity is the first goal. Internal representation may use Cython extension
types and primitive arrays, but observed behavior must match Python.
Implemented and verified with `tests/test_cython_queue.py`.

## D3: Cython Replay Book Golden Parity
**Outcome**:
A Cython replay book/backend can process existing golden replay fixtures and
match Python fills and snapshots.
**Demo**:
```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_cython_backend_contract
```
**Acceptance Checks**:
- [x] Pure market book/trade behavior matches fixtures.
- [x] Limit-order promotion and maker fills match fixtures.
- [x] Reduction-then-fill behavior matches fixtures.
- [x] The backend advertises supported fixture names.
**Dependencies**:
D1, D2.
**Notes**:
Do not broaden behavior until these fixtures pass.
Implemented with the optional `CythonReplayEngine` backend and expanded golden
fixtures.

## D4: Typed Batch Queue Runner And Benchmarks
**Outcome**:
The Cython full-queue backend can also run a typed replay batch path for
benchmarking, while one-step backend methods remain available for parity tests.
**Demo**:
```bash
PYTHONPATH=src:cython PYTHONDONTWRITEBYTECODE=1 python3 benchmarks/replay_perf.py --events 100000
```
**Acceptance Checks**:
- [x] Benchmark output includes Cython queue backend cases when available.
- [x] Benchmark output remains usable without Cython.
- [x] Results separate Python object-step backend cost from typed batch replay cost.
- [x] No production switch is recommended without parity and benchmark evidence.
**Dependencies**:
D3.
**Notes**:
Batch replay is for throughput measurement. One-step contract methods exist for
safe integration and fixture parity.
Implemented with `run_queue_replay_batches(...)` and queue benchmark cases.

## D5: Integration Handoff And Decision Record
**Outcome**:
Docs describe the Cython full-queue backend status, build/test commands,
limitations, parity results, and the conditions under which it can be used in
higher-level backtesting.
**Demo**:
```bash
sed -n '1,320p' docs/cython_queue_backend.md
```
**Acceptance Checks**:
- [x] Docs state that Python remains the reference implementation.
- [x] Docs explain optional backend selection and skip behavior.
- [x] Docs summarize parity and benchmark results.
- [x] Docs list remaining gaps before production use.
**Dependencies**:
D1-D4.
**Notes**:
This should make the integration posture unambiguous: parallel backend first,
gradual opt-in later.
Implemented in `docs/cython_queue_backend.md`.
