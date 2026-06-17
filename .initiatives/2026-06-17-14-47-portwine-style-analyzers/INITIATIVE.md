# Initiative: Portwine-Style HFT Output Analyzers

## Stack
- Language: Python 3.14 with optional Cython extensions
- Package manager: uv-backed local commands
- Test runner: pytest
- Build: Cython extension build through `scripts/test_full_coverage.sh`
- UI: Notebook examples only
- CI: No repository workflow discovered in this workspace

## Goal
Add a Portwine-style analyzer system for Trilobite simulation outputs. Analyzers should be small classes with `analyze(actions, responses, ...)` as the primary API, optional `plot(...)`, constructor-based configuration, and plain dictionary/list outputs. The first analyzer set should derive inventory, cash, fill metrics, order lifecycle, and equity/PnL-style outputs from the lean `strategy_actions` and `exchange_responses` contract.

## Problem Statement
The simulator now emits lean per-run outputs, but users still need a consistent way to derive useful reports from those rows. Ad hoc notebook-local derivations are fine for demos, but they will not scale to strategy validation, reproducible HFT testing, or repeated comparisons across thousands of runs. Portwine already has a simple analyzer pattern: a lightweight `Analyzer` base class, class-per-analysis modules, constructor config, `analyze(...)` returning plain results, optional plotting, and package-level exports. Trilobite should adopt that style while preserving the lean simulator boundary.

## Success Definition
Trilobite has a `trilobite_sim.analyzers` package with:

- `Analyzer` base class shaped like Portwine but using `analyze(actions, responses, *args, **kwargs)`.
- Concrete analyzers for inventory/cash, fill metrics, order lifecycle, and equity from market-event context.
- Tests proving analyzers consume only `StrategyActionEvent` and `ExchangeResponseEvent` rows, with market events passed only where required.
- A notebook or documentation example showing analyzer usage against the existing lean output demo.

## Non-Goals
- Change replay runner outputs.
- Add analyzer results to `SimulationOutput`.
- Add public `FillTable`, `MarketMarkSeries`, or other intermediate table classes.
- Design plotting-heavy dashboards.
- Build latency, markout, or feature attribution analyzers in the first pass.
- Add pandas as a hard dependency unless already available through the environment and clearly justified.

## Constraints
- Preserve the lean output contract: `actions` and `responses` remain the only run outputs.
- Analyzer APIs should stay close to Portwine's class pattern.
- Most analyzers should accept exactly `analyze(actions, responses)`.
- Analyzers requiring market prices should take market events through constructor config or explicit optional parameters, not through simulator output.
- Return plain dictionaries/lists of dictionaries so downstream notebooks and tests can use them directly.
- Maintain the repository's 100% coverage gate.

## Assumptions
- `actions` are tuples/lists of `StrategyActionEvent`.
- `responses` are tuples/lists of `ExchangeResponseEvent`.
- `fill` responses have payload fields `order_id`, `side`, `price`, `qty`, and `maker`.
- `ack` responses have payload fields `action_id` and `order_id`.
- Market-event-aware equity analysis can initially support generic `book_level` events with `side`, `price`, and `qty` payloads.

## Risk Posture
Medium-low. The analyzer framework should be isolated from the replay engine, but the equity analyzer can become too ambitious if it tries to solve every mark convention immediately. The main risk is overbuilding; the MVP should keep return shapes plain and avoid new domain object layers.

## Next Step
Run planning for this initiative.
