# Analysis Report: Portwine-Style HFT Output Analyzers

## Executive Summary
- Portwine's analyzer architecture is intentionally lightweight and maps well to Trilobite: base class, concrete analyzer classes, `analyze(...)`, optional `plot(...)`, plain result objects.
- Trilobite has the right input shape now: lean `SimulationOutput.actions` and `SimulationOutput.responses` rows are stable enough for analyzer consumption.
- Current notebooks/tests already contain repeated local derivations for fills, inventory, and cash; these should move behind analyzers.
- Equity/PnL needs market-event context, but that context should be injected into the analyzer, not returned by the simulator.

## Findings

### 1. Portwine's base analyzer API is simple enough to copy conceptually
- Evidence: `/Users/stuart/Developer/PycharmProjects/portwine/portwine/analyzers/base.py` defines only `Analyzer.analyze(results, *args, **kwargs)` and `Analyzer.plot(results, *args, **kwargs)`.
- Impact: Trilobite does not need a registry framework or large abstraction to start. A comparable base class can keep the API familiar while adapting the signature to HFT simulation outputs.
- Recommendation: Add `trilobite_sim.analyzers.base.Analyzer` with `analyze(actions, responses, *args, **kwargs)` and `plot(actions, responses, *args, **kwargs)`.
- Risk: Copying Portwine's exact `results` dict signature would hide the intentionally lean `actions, responses` shape.

### 2. Portwine analyzers return plain results instead of mutating the backtester
- Evidence: `EquityDrawdownAnalyzer.analyze` returns a dictionary of stats; `TransactionCostAnalyzer.analyze` returns a dictionary with performance, equity curves, costs, and benchmark entries.
- Impact: This matches the user's preference: analyzers should derive reports from run outputs without adding fields to the simulator return object.
- Recommendation: Return plain dicts/lists from Trilobite analyzers and keep all calculation state internal to the analyzer call.
- Risk: Inconsistent result keys across analyzers can make notebooks harder to use; first analyzers should use predictable names.

### 3. Trilobite already has repeated ad hoc analyzer logic in tests/notebooks
- Evidence: `tests/test_notebook_market_making_integration.py` derives fill payloads, position, cash ticks, buy/sell qty, maker fill count, and top fill prices directly from `run.output.responses`.
- Impact: The codebase has a concrete target for the first analyzers. The logic is useful but should not remain duplicated across notebooks and tests.
- Recommendation: Start with `InventoryAnalyzer` and `FillMetricsAnalyzer`, then migrate notebook-local derivations to those analyzers.
- Risk: Moving too much notebook assertion logic at once may obscure expected deterministic values.

### 4. Order lifecycle can be derived from the lean rows without simulator changes
- Evidence: `strategy_actions` rows carry `action_id`, `trigger`, type, timestamp, and payload; `ack` responses link `action_id` to `order_id`; `fill` responses link by `order_id`.
- Impact: A useful order lifecycle report can be built from actions/responses alone: submitted orders, acked orders, filled quantity, first/last fill time, open quantity approximation, and order status.
- Recommendation: Add `OrderLifecycleAnalyzer` after inventory/fill metrics, using plain dictionaries keyed or grouped by `order_id`.
- Risk: Cancel/reduce/replace semantics can get complex; MVP should report observed row facts and conservative status rather than pretending to be a full OMS.

### 5. Equity/PnL requires market context but should keep the same analyzer style
- Evidence: Current lean output intentionally excludes market events; README documents market events as caller-owned input. Equity needs a mark price from market events to value open inventory.
- Impact: `analyze(actions, responses)` is enough for realized cash and position but not enough for unrealized equity unless positions are flat.
- Recommendation: Implement `EquityAnalyzer(market_events, mark='mid')` with `analyze(actions, responses)` so the call site stays Portwine-like while market context is constructor configuration.
- Risk: Book reconstruction and mark conventions can grow quickly; the first version should support simple best bid/ask/mid marks and document limitations.

### 6. Package exports should mimic Portwine but may not need eager auto-scan initially
- Evidence: Portwine `analyzers/__init__.py` eagerly imports sibling modules and re-exports concrete analyzer classes.
- Impact: Auto-discovery gives a convenient user API but can hide import errors and is unnecessary for a small first analyzer package.
- Recommendation: Use explicit exports first: `Analyzer`, `InventoryAnalyzer`, `FillMetricsAnalyzer`, `OrderLifecycleAnalyzer`, `EquityAnalyzer`. Consider auto-scan later if the package grows.
- Risk: Eager auto-scan can make tests brittle and increase import side effects.

## Quick Wins
- Add `src/trilobite_sim/analyzers/base.py`.
- Add explicit `src/trilobite_sim/analyzers/__init__.py` exports.
- Move existing local fill/inventory derivations into `InventoryAnalyzer` and `FillMetricsAnalyzer`.
- Add tests using the small notebook demo tape.

## Medium Changes
- Add `OrderLifecycleAnalyzer` for `action_id`/`order_id` lifecycle reconstruction.
- Add `EquityAnalyzer` with market-event context and mid/bid/ask marking.
- Update `notebooks/08_lean_simulation_outputs.ipynb` to demonstrate analyzers.
- Add README docs for analyzer usage.

## High-Risk Decisions
- Whether to include pandas in analyzer returns. Recommendation: no for MVP.
- Whether equity should use constructor market events or `analyze(actions, responses, market_events=...)`. Recommendation: constructor config for Portwine-style ergonomics.
- Whether order lifecycle should model cancel/reduce/replace fully. Recommendation: report conservative observed state first.

## Guardrails
- Do not change `SimulationOutput`.
- Do not add analyzer fields to replay output.
- Do not create public intermediate table classes.
- Keep analyzers independently testable with plain action/response rows.
- Keep plotting optional and minimal.
