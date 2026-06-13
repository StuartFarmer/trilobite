"""Optional Cython strategy implementations for trilobite_sim."""

from __future__ import annotations

try:
    from trilobite_sim_cython.queue_backend import (
        CythonPriceLevelQueue,
        CythonReplayEngine,
    )
    from trilobite_sim_cython.strategies import (
        CythonOneShotLimitStrategy,
        count_quoteable_spreads,
        should_quote_spread,
    )
    from trilobite_sim_cython.typed_replay import run_quoteable_spread_loop
except ImportError as exc:  # pragma: no cover - import path before build
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None

__all__ = [
    "CythonPriceLevelQueue",
    "CythonReplayEngine",
    "CythonOneShotLimitStrategy",
    "count_quoteable_spreads",
    "run_quoteable_spread_loop",
    "should_quote_spread",
]
