"""Adapters between generic dict events and canonical simulator events."""

from __future__ import annotations

from typing import Any

from trilobite_sim.events import (
    BookAction,
    BookLevelEvent,
    Event,
    MarketEvent,
    Side,
    TradeEvent,
)


KNOWN_MARKET_EVENT_TYPES = frozenset({"book_level", "trade"})


def market_event_from_generic(event: Event) -> MarketEvent | None:
    """Convert a known generic event into a canonical market event."""

    if event.type == "book_level":
        return BookLevelEvent(
            ts_ns=event.ts_ns,
            side=_coerce_side(_required(event.payload, "side")),
            price=_required_int(event.payload, "price"),
            qty=_required_int(event.payload, "qty"),
            action=_coerce_book_action(event.payload.get("action", "set")),
            seq=event.seq,
        )
    if event.type == "trade":
        return TradeEvent(
            ts_ns=event.ts_ns,
            taker_side=_coerce_side(_required(event.payload, "taker_side")),
            price=_required_int(event.payload, "price"),
            qty=_required_int(event.payload, "qty"),
            trade_id=event.payload.get("trade_id"),
            seq=event.seq,
        )
    return None


def _required(payload: dict[str, Any], key: str) -> Any:
    try:
        return payload[key]
    except KeyError as exc:
        raise KeyError(f"missing required payload key: {key}") from exc


def _required_int(payload: dict[str, Any], key: str) -> int:
    value = _required(payload, key)
    if not isinstance(value, int):
        raise TypeError(f"{key} must be an int")
    return value


def _coerce_side(side: Side | str) -> Side:
    if side is Side.BID or side == "bid":
        return Side.BID
    if side is Side.ASK or side == "ask":
        return Side.ASK
    raise ValueError(f"unsupported side: {side!r}")


def _coerce_book_action(action: BookAction | str) -> BookAction:
    if action is BookAction.SET or action == "set":
        return BookAction.SET
    if action is BookAction.DELETE or action == "delete":
        return BookAction.DELETE
    raise ValueError(f"unsupported book action: {action!r}")

