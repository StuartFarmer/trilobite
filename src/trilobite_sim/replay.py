"""Replay loop for canonical market events and strategy actions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from trilobite_sim.book import MarketReplayBook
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
    TradeEvent,
)
from trilobite_sim.strategy import Strategy


@dataclass(slots=True)
class ReplayResult:
    """Outputs captured from a replay run."""

    fills: list[FillEvent] = field(default_factory=list)
    actions: list[OrderAction] = field(default_factory=list)


def run_replay(
    events: Iterable[MarketEvent],
    *,
    book: MarketReplayBook,
    strategy: Strategy,
) -> ReplayResult:
    """Process market events, then strategy actions, in deterministic order."""

    result = ReplayResult()
    for event in events:
        result.fills.extend(_apply_market_event(book, event))
        action = strategy.on_event(event, book)
        if action is not None:
            result.actions.append(action)
            result.fills.extend(_apply_order_action(book, action))
    return result


def _apply_market_event(
    book: MarketReplayBook,
    event: MarketEvent,
) -> list[FillEvent]:
    if isinstance(event, BookLevelEvent):
        book.apply_book_event(event)
        return []
    if isinstance(event, TradeEvent):
        return book.apply_trade_event(event)
    raise TypeError(f"unsupported market event: {event!r}")


def _apply_order_action(
    book: MarketReplayBook,
    action: OrderAction,
) -> list[FillEvent]:
    if isinstance(action, LimitOrderAction):
        book.apply_limit_order(action)
        return []
    if isinstance(action, MarketOrderAction):
        return book.apply_market_order(action)
    if isinstance(action, CancelOrderAction):
        book.cancel_order(action)
        return []
    if isinstance(action, ReduceOrderAction):
        book.reduce_order(action)
        return []
    if isinstance(action, ReplaceOrderAction):
        book.replace_order(action)
        return []
    raise NotImplementedError(f"unsupported order action: {action!r}")
