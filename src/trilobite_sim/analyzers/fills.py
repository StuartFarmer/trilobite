"""Fill metrics analyzers."""

from __future__ import annotations

from trilobite_sim.analyzers.base import Analyzer


class FillMetricsAnalyzer(Analyzer):
    """Derive basic fill metrics from exchange response rows."""

    def analyze(self, actions, responses):
        fill_count = 0
        maker_fill_count = 0
        total_fill_qty = 0
        buy_qty = 0
        sell_qty = 0
        buy_notional = 0
        sell_notional = 0

        for response in responses:
            if response.type != "fill":
                continue
            fill_count += 1
            fill = response.payload
            qty = fill["qty"]
            notional = fill["price"] * qty
            total_fill_qty += qty
            if fill["maker"]:
                maker_fill_count += 1
            if fill["side"] == "bid":
                buy_qty += qty
                buy_notional += notional
            else:
                sell_qty += qty
                sell_notional += notional

        taker_fill_count = fill_count - maker_fill_count
        return {
            "fill_count": fill_count,
            "maker_fill_count": maker_fill_count,
            "taker_fill_count": taker_fill_count,
            "total_fill_qty": total_fill_qty,
            "buy_qty": buy_qty,
            "sell_qty": sell_qty,
            "buy_notional": buy_notional,
            "sell_notional": sell_notional,
            "avg_buy_price": buy_notional / buy_qty if buy_qty else None,
            "avg_sell_price": sell_notional / sell_qty if sell_qty else None,
            "maker_ratio": maker_fill_count / fill_count if fill_count else 0.0,
        }
