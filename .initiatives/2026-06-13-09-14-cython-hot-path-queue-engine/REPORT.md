# Analysis Report: Cython Hot Path Queue Engine

## Current Shape

- `src/trilobite_sim/queue.py` is the pure Python queue reference.
- `src/trilobite_sim/book.py` owns aggregate book state and promotes levels into
  queues when our orders join a price level.
- `src/trilobite_sim/engine.py` exposes `PythonReplayEngine` as the reference
  backend contract.
- `cython/trilobite_sim_cython/queue_backend.pyx` mirrors the Python behavior
  but uses Python lists, dicts, enums, and `FillEvent` objects in the hot path.
- `run_queue_replay_batches` accepts primitive arrays but currently calls the
  object backend and then converts Python fill objects into primitive arrays.

## Bottleneck

The Cython boundary is not the main issue. The hot path still performs Python
work:

- `_decode_side` returns Python enum objects for every event.
- `_apply_trade_values` returns a Python list.
- `CythonPriceLevelQueue.consume_trade` creates `FillEvent` dataclasses.
- `_append_fill_rows` unpacks those objects back into primitive output arrays.
- Queue chunks are managed with Python list operations and front deletes.

## Target Architecture

Keep three layers:

1. Python reference path for correctness.
2. Cython object backend for backend contract compatibility and snapshots.
3. Cython primitive batch hot path for throughput.

The hot path should operate on encoded side/kind integers and write fills
directly into primitive output arrays. Later waves can replace Python chunk
storage with typed chunk arrays once primitive parity is proven.

## Recommended First Cut

Add direct primitive fill collection for batch replay:

- Add Cython helpers that consume trades and append primitive fill columns.
- Keep `consume_trade` returning `FillEvent` for object-level API parity.
- Route `run_queue_replay_batches` through the primitive helper.
- Add tests that compare batch output to `PythonReplayEngine`.
- Add benchmark line for the optimized path.

## Validation Strategy

- Default `unittest` suite remains runnable without Cython built.
- Cython tests skip when the extension is unavailable.
- Cython build plus focused tests validate optimized path parity.
- Benchmark suite reports Python object, Cython object, Cython batch, and Cython
  optimized batch rates separately.

