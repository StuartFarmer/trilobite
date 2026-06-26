"""Portwine-style analyzers for simulation output rows."""

from __future__ import annotations

from trilobite.analyzers.base import Analyzer
from trilobite.analyzers.equity import EquityAnalyzer
from trilobite.analyzers.fills import FillMetricsAnalyzer
from trilobite.analyzers.inventory import InventoryAnalyzer
from trilobite.analyzers.orders import OrderLifecycleAnalyzer


__all__ = [
    "Analyzer",
    "EquityAnalyzer",
    "FillMetricsAnalyzer",
    "InventoryAnalyzer",
    "OrderLifecycleAnalyzer",
]
