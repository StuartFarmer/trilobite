# Initiative: Cython End-To-End Replay Surfaces

## Stack
- Language: Python 3.14 with optional Cython extension modules
- Package manager: `uv` for ephemeral Cython/setuptools build dependencies
- Test runner: `unittest`
- Build: `cython/setup.py build_ext --inplace`
- UI: None

## Goal

Create parallel Cython implementations for the replay loop, event representation,
action representation, and fill representation so the hot replay path can stay
inside Cython from typed market input through primitive fills/actions, while the
current Python object implementation remains the behavioral reference.

## Problem Statement

The current Cython queue batch path is fast once typed arrays are provided, but
the overall system still has object-oriented Python surfaces around it:

- `run_replay` loops over Python event dataclasses and calls a Python strategy
  hook per event.
- `events.py` defines the authoritative event/action/fill dataclasses.
- `cython_events.py` has typed market and limit-action batches, but no typed fill
  batch object and no full typed replay-result surface.
- `queue_backend.pyx` can process typed market/action arrays, but it does not own
  a general replay loop with a strategy/action generator inside Cython.
- Object APIs still materialize `FillEvent` for compatibility.

The next step is not to delete those Python surfaces. It is to create parallel
typed Cython surfaces that can be equality-tested against the Python reference.

## Success Definition

- Python dataclass events/actions/fills remain authoritative and unchanged.
- Typed Cython-facing event/action/fill batch classes exist in Python-side
  support code.
- Cython owns a typed replay loop that consumes event columns, invokes a compiled
  strategy/action policy, applies actions to the queue backend, and emits typed
  action/fill columns.
- The typed replay result can materialize Python `OrderAction` and `FillEvent`
  objects after the loop for comparison/debugging.
- Tests compare the Cython typed loop against `run_replay` for deterministic
  strategies and golden cases.
- Benchmarks distinguish object-loop, Cython object-backend, queue batch hot
  path, and end-to-end typed replay path.

## Non-Goals
- Replacing `run_replay`.
- Removing Python dataclass events/actions/fills.
- Supporting arbitrary Python callback strategies inside the compiled loop.
- Implementing every future order action before the Python reference supports it.
- Implementing venue-specific readers or packed binary file IO in this step.
- Implementing PnL/fee accounting.

## Constraints
- This must be additive and parallel.
- Python reference behavior remains the oracle.
- The default test suite must still run without Cython built.
- Cython-specific tests must skip cleanly when extensions are unavailable.
- Generated `.c`, `.cpp`, `.so`, build, and cache outputs remain ignored.
- Current market-order support in the Python reference must be handled carefully:
  either included in typed action encoding or explicitly scoped out with tests.

## Assumptions
- The first compiled strategy policy should be deterministic and minimal, likely
  a one-shot limit strategy equivalent to `OneShotLimitStrategy`.
- For speed, the compiled loop should work on primitive `array("q")` buffers and
  memoryviews, not Python event/action/fill objects.
- Materializing Python objects after a batch completes is acceptable for tests
  and debugging.
- Higher-level Python strategy callbacks are a separate compatibility lane, not
  the hot lane.

## Risk Posture

High. This initiative crosses the replay sequencing boundary, not just queue
mechanics. The primary risk is semantic drift in event/action order:

```text
Python run_replay:
  apply market event
  strategy sees post-event book
  apply strategy action
```

The Cython typed loop must preserve that ordering exactly for supported strategy
policies, otherwise fill timing and queue position will drift.

