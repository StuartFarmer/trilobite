"""Minimal strategy protocol for the replay POC."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from trilobite_sim.events import Event, LimitOrderAction, OrderAction, Side
from trilobite_sim.state_view import MarketStateView


ActionResult = OrderAction | Sequence[OrderAction] | None


class Strategy(Protocol):
    """Strategy hook used by the generic replay loop."""

    def on_start(self, state: MarketStateView) -> None:
        """Called before event processing starts."""

    def on_event(
        self,
        event: Event,
        state: MarketStateView,
    ) -> ActionResult:
        """Return zero, one, or many order actions for the current event."""

    def on_stop(self, state: MarketStateView) -> None:
        """Called after event processing stops."""


class NoopStrategy:
    """Strategy that never emits actions."""

    def on_start(self, state: MarketStateView) -> None:
        return None

    def on_event(
        self,
        event: Event,
        state: MarketStateView,
    ) -> None:
        return None

    def on_stop(self, state: MarketStateView) -> None:
        return None


@dataclass(slots=True)
class OneShotLimitStrategy:
    """Emit one configured limit order on the first observed market event."""

    order_id: int
    side: Side
    price: int
    qty: int
    _sent: bool = False

    def on_start(self, state: MarketStateView) -> None:
        return None

    def on_event(
        self,
        event: Event,
        state: MarketStateView,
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

    def on_stop(self, state: MarketStateView) -> None:
        return None
