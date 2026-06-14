# Initiative: Strategy Loop MVP API

## Stack

- Language: Python, Cython
- Package manager: minimal `pyproject.toml`; Cython build currently uses `uv run --with cython --with setuptools python setup.py build_ext --inplace`
- Test runner: pytest configuration exists, but current validation commonly uses `python3 -m unittest discover -s tests`
- Build: Cython extensions under `cython/`
- UI: notebooks under `notebooks/`
- CI: no workflow evidence found in the inspected files

## Goal

Introduce a simple strategy-loop API that supports arbitrary timestamped events with dict payloads, read-only state access, and strategy-returned actions as the only mutation path.

## Problem Statement

The current replay loop is built around canonical market-data event types and passes the mutable `MarketReplayBook` directly into strategies. That was useful for the queue simulator proof of concept, but it is too narrow for the intended backtesting architecture:

- data prep should be free to emit arbitrary event types;
- strategies should receive a read-only state view rather than mutable simulator internals;
- strategies should own their own runtime context;
- the backtester should normalize one-or-many strategy actions and execute them centrally;
- known market-data event types should still adapt cleanly into the existing Python/Cython replay engines.

## Success Definition

The repo has an MVP strategy-loop surface with:

- a generic `Event` dataclass using `ts_ns`, `type`, `payload`, `symbol`, `source`, `seq`, and `meta`;
- a strategy protocol with `on_start(state)`, `on_event(event, state)`, and `on_stop(state)`;
- action normalization for `None`, one action, or a list/tuple of actions;
- a read-only state view that does not expose mutable `MarketReplayBook` internals;
- compatibility adapters for current `BookLevelEvent` and `TradeEvent` behavior;
- tests proving old market replay behavior still works.

## Non-Goals

- Do not replace the Cython typed batch event format in this initiative.
- Do not force typed payload classes for all event kinds.
- Do not introduce a full plugin system for strategies.
- Do not implement multi-symbol backtesting yet.
- Do not remove existing `BookLevelEvent` and `TradeEvent` compatibility until there is a proven migration path.

## Constraints

- The current Python reference remains authoritative for semantics.
- The Cython backends rely on typed market/action batches for performance and should keep those hot paths available.
- Strategies must not mutate engine/book state directly.
- The initial MVP should prefer simple Python ergonomics over generic typing.

## Assumptions

- Event ordering is handled by data prep before events enter the backtester.
- The initial system remains single-symbol in execution, even if `Event.symbol` exists for provenance and future routing.
- Event payloads can be plain dictionaries until repeated usage justifies typed payloads.
- Action objects may remain the current dataclasses initially, even if later adapters support dict actions.

## Risk Posture

Moderate. The API change touches the central loop and strategy contract, but it can be introduced as an additive path beside the existing market-event replay loop. The main risk is leaking mutable state through the state view or breaking current notebook/tests that expect direct `MarketReplayBook` access.

## Next Step

Run planning for this initiative.

