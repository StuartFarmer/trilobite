"""Read-only strategy-facing state views."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from trilobite_sim.book import MarketReplayBook
from trilobite_sim.events import Side


Snapshot = tuple[tuple[str, int, int | None], ...]


@runtime_checkable
class MarketStateView(Protocol):
    """Read-only state available to strategies."""

    def best_bid(self) -> int | None:
        """Return current best bid price."""

    def best_ask(self) -> int | None:
        """Return current best ask price."""

    def level_qty(self, side: Side | str, price: int) -> int:
        """Return total modeled quantity at a price level."""

    def snapshot_level(self, side: Side | str, price: int) -> Snapshot:
        """Return normalized chunks at a price level."""

    def order(self, order_id: int) -> object | None:
        """Return order state if available."""

    def open_orders(self) -> tuple[object, ...]:
        """Return open order states if available."""

    def position(self) -> int:
        """Return current position."""

    def realized_pnl(self) -> int | float:
        """Return realized PnL."""


class ReplayStateBackend(Protocol):
    """Minimal backend surface needed to expose a strategy state view."""

    def best_bid(self) -> int | None:
        """Return current best bid price."""

    def best_ask(self) -> int | None:
        """Return current best ask price."""

    def snapshot(self, side: Side, price: int) -> Snapshot:
        """Return normalized chunks at a price level."""


@dataclass(frozen=True, slots=True)
class EngineStateView:
    """Read-only view over any replay backend with a snapshot contract."""

    _engine: ReplayStateBackend

    def best_bid(self) -> int | None:
        return self._engine.best_bid()

    def best_ask(self) -> int | None:
        return self._engine.best_ask()

    def level_qty(self, side: Side | str, price: int) -> int:
        return sum(chunk[1] for chunk in self.snapshot_level(side, price))

    def snapshot_level(self, side: Side | str, price: int) -> Snapshot:
        return self._engine.snapshot(_coerce_side(side), price)

    def order(self, order_id: int) -> object | None:
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        return None

    def open_orders(self) -> tuple[object, ...]:
        return ()

    def position(self) -> int:
        return 0

    def realized_pnl(self) -> int:
        return 0


@dataclass(frozen=True, slots=True)
class BookStateView:
    """Read-only view over `MarketReplayBook` for strategy callbacks."""

    _book: MarketReplayBook

    def best_bid(self) -> int | None:
        return self._book.best_bid()

    def best_ask(self) -> int | None:
        return self._book.best_ask()

    def level_qty(self, side: Side | str, price: int) -> int:
        return sum(chunk[1] for chunk in self.snapshot_level(side, price))

    def snapshot_level(self, side: Side | str, price: int) -> Snapshot:
        return self._book.snapshot(_coerce_side(side), price)

    def order(self, order_id: int) -> object | None:
        if order_id <= 0:
            raise ValueError("order_id must be positive")
        return None

    def open_orders(self) -> tuple[object, ...]:
        return ()

    def position(self) -> int:
        return 0

    def realized_pnl(self) -> int:
        return 0


def _coerce_side(side: Side | str) -> Side:
    if side is Side.BID or side == "bid":
        return Side.BID
    if side is Side.ASK or side == "ask":
        return Side.ASK
    raise ValueError(f"unsupported side: {side!r}")
