"""Lean per-run simulator output rows."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from trilobite_sim.events import (
    CancelOrderAction,
    FillEvent,
    LimitOrderAction,
    MarketOrderAction,
    OrderAction,
    ReduceOrderAction,
    ReplaceOrderAction,
)


@dataclass(frozen=True, slots=True)
class StrategyActionEvent:
    """A strategy-generated action row emitted by a simulation run."""

    action_id: int
    ts_ns: int
    trigger: int
    type: str
    payload: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_positive("action_id", self.action_id)
        _require_non_negative("ts_ns", self.ts_ns)
        _require_non_negative("trigger", self.trigger)
        _require_non_empty_string("type", self.type)
        _require_dict("payload", self.payload)


@dataclass(frozen=True, slots=True)
class ExchangeResponseEvent:
    """A simulated exchange response row emitted by a simulation run."""

    response_id: int
    ts_ns: int
    type: str
    payload: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_positive("response_id", self.response_id)
        _require_non_negative("ts_ns", self.ts_ns)
        _require_non_empty_string("type", self.type)
        _require_dict("payload", self.payload)


@dataclass(frozen=True, slots=True)
class SimulationOutput:
    """Per-run simulator output: strategy actions and exchange responses only."""

    actions: tuple[StrategyActionEvent, ...] = ()
    responses: tuple[ExchangeResponseEvent, ...] = ()


def strategy_action_from_order_action(
    *,
    action_id: int,
    trigger: int,
    action: OrderAction,
) -> StrategyActionEvent:
    """Serialize a typed strategy action into the lean action row contract."""

    if isinstance(action, LimitOrderAction):
        return StrategyActionEvent(
            action_id=action_id,
            ts_ns=action.ts_ns,
            trigger=trigger,
            type="new_limit",
            payload={
                "order_id": action.order_id,
                "side": action.side.value,
                "price": action.price,
                "qty": action.qty,
            },
        )
    if isinstance(action, MarketOrderAction):
        return StrategyActionEvent(
            action_id=action_id,
            ts_ns=action.ts_ns,
            trigger=trigger,
            type="market_order",
            payload={
                "order_id": action.order_id,
                "side": action.side.value,
                "qty": action.qty,
            },
        )
    if isinstance(action, CancelOrderAction):
        return StrategyActionEvent(
            action_id=action_id,
            ts_ns=action.ts_ns,
            trigger=trigger,
            type="cancel",
            payload={"order_id": action.order_id},
        )
    if isinstance(action, ReduceOrderAction):
        return StrategyActionEvent(
            action_id=action_id,
            ts_ns=action.ts_ns,
            trigger=trigger,
            type="reduce",
            payload={"order_id": action.order_id, "qty": action.qty},
        )
    if isinstance(action, ReplaceOrderAction):
        return StrategyActionEvent(
            action_id=action_id,
            ts_ns=action.ts_ns,
            trigger=trigger,
            type="replace",
            payload={
                "order_id": action.order_id,
                "side": action.side.value,
                "price": action.price,
                "qty": action.qty,
            },
        )
    raise TypeError(f"unsupported order action: {action!r}")


def ack_response_from_action(
    *,
    response_id: int,
    action_id: int,
    action: OrderAction,
) -> ExchangeResponseEvent:
    """Serialize an accepted action into a minimal exchange ack row."""

    return ExchangeResponseEvent(
        response_id=response_id,
        ts_ns=action.ts_ns,
        type="ack",
        payload={"action_id": action_id, "order_id": action.order_id},
    )


def fill_response_from_fill(
    *,
    response_id: int,
    fill: FillEvent,
) -> ExchangeResponseEvent:
    """Serialize a fill into a minimal exchange response row."""

    return ExchangeResponseEvent(
        response_id=response_id,
        ts_ns=fill.ts_ns,
        type="fill",
        payload={
            "order_id": fill.order_id,
            "side": fill.side.value,
            "price": fill.price,
            "qty": fill.qty,
            "maker": fill.maker,
        },
    )


def fill_responses_from_fills(
    *,
    start_response_id: int,
    fills: list[FillEvent],
) -> tuple[ExchangeResponseEvent, ...]:
    """Serialize fills into consecutive exchange response rows."""

    return tuple(
        fill_response_from_fill(response_id=start_response_id + index, fill=fill)
        for index, fill in enumerate(fills)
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


def _require_non_empty_string(name: str, value: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a str")
    if not value:
        raise ValueError(f"{name} must be non-empty")


def _require_dict(name: str, value: dict[str, Any]) -> None:
    if not isinstance(value, dict):
        raise TypeError(f"{name} must be a dict")
