"""Minimal strategy protocol for the replay POC."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from trilobite_sim.book import MarketReplayBook
from trilobite_sim.events import LimitOrderAction, MarketEvent, OrderAction, Side


class Strategy(Protocol):
    """Callable strategy hook used by the replay loop."""

    def on_event(
        self,
        event: MarketEvent,
        book: MarketReplayBook,
    ) -> OrderAction | None:
        """Return an order action or no action for the current event."""


class NoopStrategy:
    """Strategy that never emits actions."""

    def on_event(
        self,
        event: MarketEvent,
        book: MarketReplayBook,
    ) -> None:
        return None


@dataclass(slots=True)
class OneShotLimitStrategy:
    """Emit one configured limit order on the first observed market event."""

    order_id: int
    side: Side
    price: int
    qty: int
    _sent: bool = False

    def on_event(
        self,
        event: MarketEvent,
        book: MarketReplayBook,
    ) -> LimitOrderAction | None:
        if self._sent:
            return None
        self._sent = True
        return LimitOrderAction(
            ts_ns=event.ts_ns,
            order_id=self.order_id,
            side=self.side,
            price=self.price,
            qty=self.qty,
        )
