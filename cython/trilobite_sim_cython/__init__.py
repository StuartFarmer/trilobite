"""Optional Cython strategy implementations for trilobite_sim."""

from __future__ import annotations

try:
    from trilobite_sim_cython.strategies import (
        CythonOneShotLimitStrategy,
        count_quoteable_spreads,
        should_quote_spread,
    )
except ImportError as exc:  # pragma: no cover - import path before build
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None

__all__ = [
    "CythonOneShotLimitStrategy",
    "count_quoteable_spreads",
    "should_quote_spread",
]
