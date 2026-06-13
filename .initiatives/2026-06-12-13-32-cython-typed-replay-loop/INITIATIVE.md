# Initiative: Cython Typed Replay Loop

## Stack
- Language: Python 3.14 with optional Cython extension modules
- Package manager: `uv` for ephemeral build dependencies; no committed dependency lock yet
- Test runner: `unittest`
- Build: `cython/setup.py build_ext --inplace` for the Cython prototype; Cargo/maturin exists for the separate Rust lane
- UI: None
- CI: No workflow evidence found in the current repo scan

## Goal

Move the Cython lane beyond a strategy-object smoke test into a typed event-row
and replay-loop prototype that can prove whether Pythonic compiled strategies
are viable for market replay workloads.

## Problem Statement

The repo has a working Cython extension and a fast typed bulk spread-scan
kernel, but the actual replay loop still iterates Python dataclass events and
calls Python-facing strategy methods once per event. That shape proves
compatibility, not throughput. The next Cython step needs to define a compact
typed event representation, run a Cython-owned loop over it, and return compact
outputs that the Python runner can consume.

## Success Definition

The next Cython prototype can ingest typed event arrays, run a deterministic
compiled loop with a simple strategy kernel, return compact action/fill or
signal results, and benchmark against the current Python object loop without
breaking the existing optional-extension behavior.

## Non-Goals
- Replacing the Python reference book.
- Replacing the Rust runner lane.
- Implementing full queue simulation in Cython in the first pass.
- Supporting arbitrary dynamic Python strategy plugins inside the compiled loop.
- Creating a full packaging/release workflow.

## Constraints
- The default test suite must pass when Cython is not built.
- Generated Cython `.c`, `.so`, and build artifacts must remain ignored.
- The existing `run_replay(...)` contract remains the Python reference behavior.
- The Cython path should use typed buffers or memoryviews where possible.
- The strategy authoring path should remain understandable to Python users.

## Assumptions
- Initial typed replay can focus on market-data/signal processing and simple
  order-action emission before full queue mechanics move into Cython.
- `array`, `memoryview`, or equivalent contiguous buffers are acceptable as the
  first Python-facing transport before a packed binary file reader exists.
- Correctness parity should be fixture-backed before any speed comparison is
  treated as meaningful.

## Risk Posture

Medium. The build path is proven, but Cython performance gains will disappear
if the design keeps per-event Python object dispatch. The highest-value path is
therefore typed row batches and compiled loops, which requires a clearer data
contract than the current Python dataclasses.

## Next Step
Run planning for this initiative.
