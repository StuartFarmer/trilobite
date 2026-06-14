"""Canonical event and action types for the market replay POC."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Side(Enum):
    """Book or order side."""

    BID = "bid"
    ASK = "ask"


class BookAction(Enum):
    """How a book-level market-data event changes visible depth."""

    SET = "set"
    DELETE = "delete"


@dataclass(frozen=True, slots=True)
class BookLevelEvent:
    """A normalized L2 book-level update."""

    ts_ns: int
    side: Side
    price: int
    qty: int
    action: BookAction = BookAction.SET
    seq: int | None = None

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("price", self.price)
        _require_non_negative("qty", self.qty)
        if self.action is BookAction.DELETE and self.qty != 0:
            raise ValueError("delete events must have qty=0")


@dataclass(frozen=True, slots=True)
class TradeEvent:
    """A normalized public trade print."""

    ts_ns: int
    taker_side: Side
    price: int
    qty: int
    trade_id: str | None = None
    seq: int | None = None

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("price", self.price)
        _require_positive("qty", self.qty)


@dataclass(frozen=True, slots=True)
class LimitOrderAction:
    """A strategy-generated limit order action."""

    ts_ns: int
    order_id: int
    side: Side
    price: int
    qty: int

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("order_id", self.order_id)
        _require_positive("price", self.price)
        _require_positive("qty", self.qty)


@dataclass(frozen=True, slots=True)
class MarketOrderAction:
    """A strategy-generated market order action."""

    ts_ns: int
    order_id: int
    side: Side
    qty: int

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("order_id", self.order_id)
        _require_positive("qty", self.qty)


@dataclass(frozen=True, slots=True)
class CancelOrderAction:
    """A strategy-generated cancel action for one of our resting orders."""

    ts_ns: int
    order_id: int

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("order_id", self.order_id)


@dataclass(frozen=True, slots=True)
class ReduceOrderAction:
    """Reduce one of our resting orders by quantity."""

    ts_ns: int
    order_id: int
    qty: int

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("order_id", self.order_id)
        _require_positive("qty", self.qty)


@dataclass(frozen=True, slots=True)
class ReplaceOrderAction:
    """Replace one of our resting orders with a new limit order shape."""

    ts_ns: int
    order_id: int
    side: Side
    price: int
    qty: int

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("order_id", self.order_id)
        _require_positive("price", self.price)
        _require_positive("qty", self.qty)


@dataclass(frozen=True, slots=True)
class FillEvent:
    """A simulated fill for one of our orders."""

    ts_ns: int
    order_id: int
    side: Side
    price: int
    qty: int
    maker: bool

    def __post_init__(self) -> None:
        _require_non_negative("ts_ns", self.ts_ns)
        _require_positive("order_id", self.order_id)
        _require_positive("price", self.price)
        _require_positive("qty", self.qty)


MarketEvent = BookLevelEvent | TradeEvent
OrderAction = (
    LimitOrderAction
    | MarketOrderAction
    | CancelOrderAction
    | ReduceOrderAction
    | ReplaceOrderAction
)


def _require_non_negative(name: str, value: int) -> None:
    if not isinstance(value, int):
        raise TypeError(f"{name} must be an int")
    if value < 0:
        raise ValueError(f"{name} must be non-negative")


def _require_positive(name: str, value: int) -> None:
    _require_non_negative(name, value)
    if value == 0:
        raise ValueError(f"{name} must be positive")
