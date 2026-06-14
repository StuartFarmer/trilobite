"""Optional Cython strategy implementations for trilobite_sim."""

from __future__ import annotations

try:
    from trilobite_sim_cython.queue_backend import (
        CythonPriceLevelQueue,
        CythonOrderRegistry,
        CythonReplayEngine,
        CythonTypedBook,
        CythonTypedReplayEngine,
        CythonTypedSideBook,
        ORDER_STATUS_CANCELLED,
        ORDER_STATUS_FILLED,
        ORDER_STATUS_OPEN,
        ORDER_STATUS_PARTIAL,
        ORDER_STATUS_REPLACED,
        run_one_shot_limit_replay_batches,
        run_typed_queue_replay_batches,
        run_typed_book_event_batches,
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
    "CythonOrderRegistry",
    "CythonReplayEngine",
    "CythonTypedBook",
    "CythonTypedReplayEngine",
    "CythonTypedSideBook",
    "CythonOneShotLimitStrategy",
    "count_quoteable_spreads",
    "ORDER_STATUS_CANCELLED",
    "ORDER_STATUS_FILLED",
    "ORDER_STATUS_OPEN",
    "ORDER_STATUS_PARTIAL",
    "ORDER_STATUS_REPLACED",
    "run_one_shot_limit_replay_batches",
    "run_quoteable_spread_loop",
    "run_typed_book_event_batches",
    "run_typed_queue_replay_batches",
    "should_quote_spread",
]
