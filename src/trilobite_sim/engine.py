"""Replay engine backend contract and Python reference backend."""

from __future__ import annotations

from typing import Protocol

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.events import (
    BookLevelEvent,
    CancelOrderAction,
    FillEvent,
    LimitOrderAction,
    MarketOrderAction,
    MarketEvent,
    OrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
    Side,
    TradeEvent,
)


Snapshot = tuple[tuple[str, int, int | None], ...]


class ReplayEngineBackend(Protocol):
    """Minimal backend contract shared by Python and compiled engines."""

    def apply_market_event(self, event: MarketEvent) -> list[FillEvent]:
        """Apply a public market-data event and return any fills."""

    def apply_order_action(self, action: OrderAction) -> list[FillEvent]:
        """Apply one of our order actions and return any immediate fills."""

    def snapshot(self, side: Side, price: int) -> Snapshot:
        """Return a normalized snapshot for one price level."""


class PythonReplayEngine:
    """Reference backend backed by `MarketReplayBook`."""

    def __init__(self, config: QueueConfig | None = None) -> None:
        self.book = MarketReplayBook(config)

    def apply_market_event(self, event: MarketEvent) -> list[FillEvent]:
        if isinstance(event, BookLevelEvent):
            self.book.apply_book_event(event)
            return []
        if isinstance(event, TradeEvent):
            return self.book.apply_trade_event(event)
        raise TypeError(f"unsupported market event: {event!r}")

    def apply_order_action(self, action: OrderAction) -> list[FillEvent]:
        if isinstance(action, LimitOrderAction):
            self.book.apply_limit_order(action)
            return []
        if isinstance(action, MarketOrderAction):
            return self.book.apply_market_order(action)
        if isinstance(action, CancelOrderAction):
            self.book.cancel_order(action)
            return []
        if isinstance(action, ReduceOrderAction):
            self.book.reduce_order(action)
            return []
        if isinstance(action, ReplaceOrderAction):
            self.book.replace_order(action)
            return []
        raise NotImplementedError(f"unsupported order action: {action!r}")

    def snapshot(self, side: Side, price: int) -> Snapshot:
        return self.book.snapshot(side, price)
