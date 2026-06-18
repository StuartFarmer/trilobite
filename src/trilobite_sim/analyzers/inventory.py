"""Inventory and cash analyzers."""

from __future__ import annotations

from trilobite_sim.analyzers.base import Analyzer


class InventoryAnalyzer(Analyzer):
    """Derive position and cash from fill exchange responses."""

    def analyze(self, actions, responses):
        position = 0
        cash_ticks = 0
        buy_qty = 0
        sell_qty = 0

        for response in responses:
            if response.type != "fill":
                continue
            fill = response.payload
            qty = fill["qty"]
            notional = fill["price"] * qty
            if fill["side"] == "bid":
                position += qty
                buy_qty += qty
                cash_ticks -= notional
            else:
                position -= qty
                sell_qty += qty
                cash_ticks += notional

        return {
            "position": position,
            "cash_ticks": cash_ticks,
            "buy_qty": buy_qty,
            "sell_qty": sell_qty,
        }
