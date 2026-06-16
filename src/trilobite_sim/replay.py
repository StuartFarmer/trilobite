"""Replay loop for canonical market events and strategy actions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

from trilobite_sim.book import MarketReplayBook
from trilobite_sim.engine import PythonReplayEngine
from trilobite_sim.events import (
    BookLevelEvent,
    CancelOrderAction,
    Event,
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


def normalize_actions(
    action_or_actions: OrderAction | Sequence[OrderAction] | None,
) -> tuple[OrderAction, ...]:
    """Normalize a strategy action return value into an ordered tuple."""

    if action_or_actions is None:
        return ()
    if isinstance(action_or_actions, (list, tuple)):
        return tuple(action_or_actions)
    return (action_or_actions,)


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
        for action in normalize_actions(action):
            result.actions.append(action)
            result.fills.extend(_apply_order_action(book, action))
    return result


def run_strategy_loop(
    events: Iterable[Event],
    *,
    strategy: Strategy,
    engine: PythonReplayEngine | None = None,
) -> ReplayResult:
    """Process generic events through a strategy-owned-context loop."""

    backend = engine or PythonReplayEngine()
    result = ReplayResult()
    strategy.on_start(backend.view())
    for event in events:
        result.fills.extend(backend.apply_event(event))
        for action in normalize_actions(strategy.on_event(event, backend.view())):
            result.actions.append(action)
            result.fills.extend(backend.apply_order_action(action))
    strategy.on_stop(backend.view())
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
