"""Portwine-style analyzers for simulation output rows."""

from __future__ import annotations

from trilobite_sim.analyzers.base import Analyzer
from trilobite_sim.analyzers.equity import EquityAnalyzer
from trilobite_sim.analyzers.fills import FillMetricsAnalyzer
from trilobite_sim.analyzers.inventory import InventoryAnalyzer
from trilobite_sim.analyzers.orders import OrderLifecycleAnalyzer


__all__ = [
    "Analyzer",
    "EquityAnalyzer",
    "FillMetricsAnalyzer",
    "InventoryAnalyzer",
    "OrderLifecycleAnalyzer",
]
