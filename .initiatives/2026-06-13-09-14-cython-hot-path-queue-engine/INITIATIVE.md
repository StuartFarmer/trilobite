# Initiative: Cython Hot Path Queue Engine

## Stack
- Language: Python 3.14 with optional Cython extension modules
- Package manager: `uv` for ephemeral Cython/setuptools build dependencies
- Test runner: `unittest`
- Build: `cython/setup.py build_ext --inplace`
- UI: None

## Goal

Move the queue replay hot path into typed Cython code while preserving the pure
Python simulator as the behavioral reference and keeping the existing Cython
object backend as a compatibility layer.

## Problem Statement

The current Cython queue backend has parity with the Python simulator, but its
batch replay path still pays for Python objects in the hottest loop. It stores
queue chunks in Python lists, maps encoded sides back to Python `Side` enums,
routes through object-oriented replay methods, creates `FillEvent` dataclasses,
and then converts those fills back into primitive output arrays. This makes the
compiled batch path only modestly faster than Python.

## Success Definition

- Python reference behavior remains authoritative.
- A Cython batch hot path emits primitive fill columns directly.
- The optimized path matches Python reference fills on focused fixtures.
- The existing Cython object backend remains available and contract-compatible.
- Benchmarks expose the optimized path separately from object-step backends.
- Generated Cython artifacts remain ignored and optional.

## Non-Goals
- Replacing the Python reference implementation.
- Removing the existing Cython object backend.
- Implementing modify/replace/reduce order actions.
- Replacing strategy execution with a fully compiled strategy runtime.
- Implementing venue-specific binary readers.

## Constraints
- Existing tests must not be weakened.
- New tests must compare optimized output against Python reference behavior.
- Hot-path improvements should be additive and parallel.
- The batch interface should continue to use typed primitive arrays.
- Maker-price fill semantics and queue reduction semantics must remain unchanged.

## Assumptions
- The first high-leverage win is avoiding `FillEvent` materialization in batch
  replay.
- Python dicts for price-level lookup are acceptable for the first optimized
  step if queue/fill object allocation is removed.
- Typed queue chunk storage can be introduced after primitive fill output parity
  is locked down.

## Risk Posture

Medium. The behavior is already defined by the Python reference and Cython
compatibility backend, but optimizing mutable queue state can introduce subtle
fill ordering or quantity drift. This initiative should move through small
parity-preserving steps with benchmark checkpoints after each hot-path change.

