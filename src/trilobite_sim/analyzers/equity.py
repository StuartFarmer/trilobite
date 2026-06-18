"""Equity analyzer over lean simulation rows plus caller-owned market events."""

from __future__ import annotations

from trilobite_sim.analyzers.base import Analyzer
from trilobite_sim.events import BookAction, BookLevelEvent, Event, Side


class EquityAnalyzer(Analyzer):
    """Derive cash, inventory value, and equity from responses and marks."""

    def __init__(self, market_events, *, mark: str = "mid") -> None:
        if mark not in {"mid", "bid", "ask"}:
            raise ValueError("mark must be one of: mid, bid, ask")
        self.market_events = tuple(market_events)
        self.mark = mark

    def analyze(self, actions, responses):
        del actions

        marks = _mark_updates(self.market_events, self.mark)
        fills = tuple(response for response in responses if response.type == "fill")
        timeline = [(ts_ns, 0, "mark", mark) for ts_ns, mark in marks]
        timeline.extend((fill.ts_ns, 1, "fill", fill) for fill in fills)
        timeline.sort(key=lambda row: (row[0], row[1]))

        cash_ticks = 0
        position = 0
        mark_price = None
        curve = []

        for ts_ns, _, kind, value in timeline:
            if kind == "mark":
                mark_price = value
            else:
                fill = value.payload
                qty = fill["qty"]
                notional = fill["price"] * qty
                if fill["side"] == "bid":
                    position += qty
                    cash_ticks -= notional
                else:
                    position -= qty
                    cash_ticks += notional

            inventory_value_ticks = _inventory_value(position, mark_price)
            equity_ticks = (
                None
                if inventory_value_ticks is None
                else cash_ticks + inventory_value_ticks
            )
            curve.append(
                {
                    "ts_ns": ts_ns,
                    "cash_ticks": cash_ticks,
                    "position": position,
                    "mark_price": mark_price,
                    "inventory_value_ticks": inventory_value_ticks,
                    "equity_ticks": equity_ticks,
                }
            )

        inventory_value_ticks = _inventory_value(position, mark_price)
        equity_ticks = (
            None
            if inventory_value_ticks is None
            else cash_ticks + inventory_value_ticks
        )
        return {
            "cash_ticks": cash_ticks,
            "position": position,
            "mark_price": mark_price,
            "inventory_value_ticks": inventory_value_ticks,
            "equity_ticks": equity_ticks,
            "curve": curve,
        }


def _mark_updates(market_events, mark):
    bids: dict[int, int] = {}
    asks: dict[int, int] = {}
    updates = []
    has_mark = False

    for event in market_events:
        book_update = _book_update(event)
        if book_update is None:
            continue
        ts_ns, side, price, qty, action = book_update
        levels = bids if side == "bid" else asks
        if action == "delete" or qty == 0:
            levels.pop(price, None)
        else:
            levels[price] = qty

        mark_price = _current_mark(bids, asks, mark)
        if mark_price is not None or has_mark:
            updates.append((ts_ns, mark_price))
            has_mark = mark_price is not None

    return tuple(updates)


def _book_update(event):
    if isinstance(event, BookLevelEvent):
        return (
            event.ts_ns,
            event.side.value,
            event.price,
            event.qty,
            event.action.value,
        )
    if isinstance(event, Event) and event.type == "book_level":
        return (
            event.ts_ns,
            _side_value(event.payload["side"]),
            event.payload["price"],
            event.payload["qty"],
            _book_action_value(event.payload.get("action", "set")),
        )
    return None


def _side_value(side: Side | str) -> str:
    if side is Side.BID or side == "bid":
        return "bid"
    if side is Side.ASK or side == "ask":
        return "ask"
    raise ValueError(f"unsupported side: {side!r}")


def _book_action_value(action: BookAction | str) -> str:
    if action is BookAction.SET or action == "set":
        return "set"
    if action is BookAction.DELETE or action == "delete":
        return "delete"
    raise ValueError(f"unsupported book action: {action!r}")


def _current_mark(bids: dict[int, int], asks: dict[int, int], mark: str):
    best_bid = max(bids) if bids else None
    best_ask = min(asks) if asks else None
    if mark == "bid":
        return best_bid
    if mark == "ask":
        return best_ask
    if best_bid is None or best_ask is None:
        return None
    return (best_bid + best_ask) / 2


def _inventory_value(position: int, mark_price):
    if mark_price is None:
        return 0 if position == 0 else None
    return position * mark_price
