"""Read-only strategy-facing state views."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from trilobite_sim.events import Side


Snapshot = tuple[tuple[str, int, int | None], ...]
OrderState = tuple[int, str, int, int, int, int, str]

_SIDE_BY_CODE = {
    1: "bid",
    2: "ask",
    "bid": "bid",
    "ask": "ask",
}
_STATUS_BY_CODE = {
    1: "open",
    2: "partial",
    3: "filled",
    4: "cancelled",
    5: "replaced",
    "open": "open",
    "partial": "partial",
    "filled": "filled",
    "cancelled": "cancelled",
    "replaced": "replaced",
}
_OPEN_STATUSES = {"open", "partial"}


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

    def snapshot_order(self, order_id: int) -> object | None:
        """Return order state if available."""

    def snapshot_orders(self) -> tuple[object, ...]:
        """Return all known order states if available."""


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
        snapshot_order = getattr(self._engine, "snapshot_order", None)
        if snapshot_order is None:
            return None
        return _normalize_order_state(snapshot_order(order_id))

    def open_orders(self) -> tuple[object, ...]:
        snapshot_orders = getattr(self._engine, "snapshot_orders", None)
        if snapshot_orders is None:
            return ()
        orders = tuple(
            order
            for order in (
                _normalize_order_state(row)
                for row in snapshot_orders()
            )
            if order is not None and order[6] in _OPEN_STATUSES
        )
        return orders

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


def _normalize_order_state(row: object | None) -> OrderState | None:
    if row is None:
        return None
    if not isinstance(row, tuple) or len(row) != 7:
        return row

    order_id, side, price, original_qty, remaining_qty, accepted_ts_ns, status = row
    return (
        order_id,
        _SIDE_BY_CODE.get(side, side),
        price,
        original_qty,
        remaining_qty,
        accepted_ts_ns,
        _STATUS_BY_CODE.get(status, status),
    )
