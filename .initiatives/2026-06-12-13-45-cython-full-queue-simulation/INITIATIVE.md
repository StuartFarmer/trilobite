# Initiative: Cython Full Queue Simulation

## Stack
- Language: Python 3.14 with optional Cython extension modules
- Package manager: `uv` for ephemeral Cython/setuptools build dependencies
- Test runner: `unittest`
- Build: `cython/setup.py build_ext --inplace` for optional Cython modules
- UI: None
- CI: No workflow evidence found in the current repo scan

## Goal

Port the full synthetic queue simulation path into Cython so a Pythonic compiled
backend can process market events, strategy limit actions, queue placement,
public reductions, trades, fills, and snapshots with parity against the Python
reference.

## Problem Statement

The Cython lane currently has a typed market-event batch and a compiled
quoteable-spread signal loop, but it does not simulate queue mechanics. The
actual order-entry simulation still lives in Python across `PriceLevelQueue` and
`MarketReplayBook`. To evaluate Cython as a serious Python-friendly alternative
to the Rust runner lane, the repo needs a Cython backend that owns the queue
state and can pass the existing golden replay fixtures.

## Success Definition

A Cython full-queue simulator can:

- ingest typed market-event and order-action rows,
- apply book updates, public trade events, and strategy limit orders,
- model queue placement and cancel/reduction policy,
- emit maker fill rows,
- expose snapshots for parity tests,
- pass the same golden fixture behavior as the Python reference and Rust spike,
- remain optional so the default Python suite works without building Cython.

## Non-Goals
- Replacing the Python reference implementation.
- Replacing the Rust-native runner direction.
- Supporting arbitrary Python callbacks inside the hot queue loop.
- Implementing modify/replace/reduce order-entry actions beyond current limit-order support.
- Implementing venue-specific binary file readers.
- Implementing fee/PnL accounting.

## Constraints
- Current Python reference behavior remains authoritative.
- Cython must not become mandatory for the default test suite.
- Generated Cython `.c`, `.so`, build directories, `.uv-cache`, and local envs remain ignored.
- The implementation must preserve maker-price fill behavior.
- Queue reduction semantics must match `optimistic_cancel_probability`.
- The first parity target is the existing golden replay fixtures, not broad venue realism.

## Assumptions
- Parallel primitive arrays are acceptable for typed inputs and outputs in the first Cython full-queue version.
- A fixed or growable Cython-internal chunk representation can replace Python `deque[QueueChunk]`.
- Full parity against current fixtures is more important than beating Python performance in the first pass.
- The Rust implementation can be used as a secondary reference, but Python tests remain the primary contract.

## Risk Posture

High. This moves from stateless/best-quote signal logic into mutable queue state,
multi-level book state, synthetic queue placement, reductions, and fill
generation. The main risk is subtle semantic drift from Python reference
behavior. The work should be broken down behind fixture parity gates.

## Next Step
Run planning for this initiative.
