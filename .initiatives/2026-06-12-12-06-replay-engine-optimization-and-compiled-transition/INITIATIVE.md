# Initiative: Replay Engine Optimization And Compiled Transition

## Stack
- Language: Python for the current POC; Rust is the preferred compiled target because `.external/lobster` is Rust and the prior engine analysis favored Lobster-style semantics.
- Package manager: None formalized beyond a minimal `pyproject.toml`; no dependency lockfile is present.
- Test runner: `unittest` works directly; `pyproject.toml` also configures pytest discovery.
- Build: No Python package build or Rust extension build exists yet.
- UI: None.
- CI: No active CI workflow observed in the repo root.

## Goal

Optimize the Python market replay simulator around the dominant pure-market L2
path, then establish a parity-tested path toward a compiled replay engine.

## Problem Statement

The Python POC now has correct, tested queue mechanics and a repeatable benchmark.
After caching aggregate queue quantities, full no-op replay improved to roughly
1.4M events/sec, but the remaining hot path is still `MarketReplayBook.apply_book_event`
and queue reduction/mutation. Most L2 book levels in market replay will never
contain one of our strategy orders, yet the current state representation stores
every level as a `PriceLevelQueue` with chunk mechanics. That makes the common
case pay for uncommon strategy-order queue modeling.

## Success Definition

The initiative succeeds when:

- Pure-market L2 book levels use a lightweight integer state until our order joins that price.
- Existing behavior remains unchanged under the current test suite.
- Golden fixtures define engine behavior independently of implementation language.
- A compiled-engine integration path is planned around parity, not a rewrite leap.
- Benchmarks show whether the pure-market fast path materially improves book update and full replay throughput.

## Non-Goals
- Building the full Rust/PyO3 engine in the first optimization pass.
- Replacing adapters, strategy code, or docs with compiled code.
- Supporting multi-symbol replay.
- Adding exact L3/MBO queue reconstruction.
- Changing public strategy-loop semantics.

## Constraints
- Existing tests must pass without changing their expectations.
- Python remains the reference implementation until compiled parity is proven.
- The L2 model remains approximate and tunable; optimization must not imply perfect queue reconstruction.
- The compiled transition should preserve integer price/quantity semantics.
- `.external/lobster` is reference code only and should not be committed as product code.

## Assumptions
- Most replayed book levels will be pure market levels with no resting strategy order.
- Strategy orders are sparse relative to public market-data events.
- Rust + PyO3 is the preferred compiled binding route unless later repo constraints argue otherwise.
- Current benchmark numbers are local-machine directional measurements, not production SLAs.

## Risk Posture

Moderate. The pure-market fast path is a meaningful internal representation
change, but the existing tests cover the critical queue and replay behavior.
The compiled transition should be staged behind parity tests to avoid replacing
a correct-but-slower reference with a fast but semantically divergent engine.

## Next Step
Run planning for this initiative.
