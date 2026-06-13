# Analysis Report: Cython End-To-End Replay Surfaces

## Findings

### 1. The Python replay loop is still the central semantic contract

Evidence:

- `src/trilobite_sim/replay.py` defines `run_replay`.
- Its order is explicit:
  1. apply the market event to the book,
  2. call `strategy.on_event(event, book)`,
  3. append and apply the returned action.

Impact:

The Cython end-to-end loop must match this sequencing. A faster loop that emits
actions before applying the market event, or that lets strategy state observe a
different book state, will produce wrong queue placement and wrong fills.

### 2. Python dataclasses are complete enough for reference but too expensive for the hot path

Evidence:

- `src/trilobite_sim/events.py` defines `BookLevelEvent`, `TradeEvent`,
  `LimitOrderAction`, `MarketOrderAction`, `CancelOrderAction`, and `FillEvent`.
- `src/trilobite_sim/replay.py` stores results as `list[FillEvent]` and
  `list[OrderAction]`.

Impact:

The dataclasses should remain the reference and materialization target, but the
hot path needs primitive typed columns for events, actions, and fills.

### 3. Current typed support is incomplete

Evidence:

- `src/trilobite_sim/cython_events.py` defines `CythonEventBatch` and
  `CythonOrderActionBatch`.
- There is no `CythonFillBatch`.
- `order_actions_to_cython_batch` currently supports `LimitOrderAction`; the
  Python reference also has `MarketOrderAction`.

Impact:

The typed surface needs a fill batch and an explicit action-kind policy. Either
market orders are added to typed action encoding, or the first typed loop must
clearly scope itself to limit actions and prove parity only for those cases.

### 4. The queue batch hot path is strong but not end-to-end

Evidence:

- `cython/trilobite_sim_cython/queue_backend.pyx` exposes
  `run_queue_replay_batches`.
- It accepts precomputed market/action arrays and returns primitive fill arrays.
- It does not call strategy code or produce a full replay result containing both
  actions and fills.

Impact:

The next Cython layer should sit above this queue engine: a typed replay runner
that owns event sequencing and action generation, then delegates order-book
effects to the Cython queue backend internals.

### 5. There are already two Cython lanes that should remain separate

Evidence:

- `cython/trilobite_sim_cython/typed_replay.pyx` has a typed quoteable-spread
  signal loop.
- `cython/trilobite_sim_cython/queue_backend.pyx` has the queue simulator and
  batch hot path.
- `cython/trilobite_sim_cython/strategies.pyx` provides object-style strategy
  compatibility.

Impact:

The new end-to-end loop should avoid blurring compatibility and hot-path APIs.
Object-style Cython strategies are useful, but compiled typed policies are the
path to performance.

## Recommendations

### Recommendation 1: Add typed fill and replay-result surfaces first

Create Python-side dataclasses for:

```text
CythonFillBatch
CythonReplayResultBatch
```

These should use the same `array("q")` buffers as existing event/action batches
and include materializers back to Python `FillEvent` and `OrderAction`.

### Recommendation 2: Add explicit action-kind coverage

Define typed action kinds for:

```text
ACTION_LIMIT
ACTION_MARKET
```

If cancel remains unsupported by the backend, keep it explicit and fail clearly.
Do not silently drop unsupported action rows.

### Recommendation 3: Build a compiled one-shot limit replay loop first

Use a policy equivalent to `OneShotLimitStrategy`:

```text
apply event
if not sent: emit one limit order at current event ts
apply action
emit primitive actions and fills
```

This gives a direct equality target against `run_replay` without requiring a
general strategy callback ABI yet.

### Recommendation 4: Keep Python materialization outside the hot loop

The Cython loop should emit primitive arrays. Python object materialization
should happen only for:

```text
tests
debugging
small interactive runs
```

### Recommendation 5: Benchmark end-to-end, not only the queue backend

Add benchmark cases that compare:

```text
python run_replay + Python strategy
Cython object strategy inside run_replay
Cython queue batch hot path with precomputed actions
Cython end-to-end typed replay loop
```

This will show the actual benefit of moving strategy/action generation into the
compiled path.

