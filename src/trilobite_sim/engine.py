"""Replay engine backend contract and Python reference backend."""

from __future__ import annotations

from importlib import import_module
from typing import Literal, Protocol, TypeAlias, cast

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.event_adapters import market_event_from_generic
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
    Side,
    TradeEvent,
)
from trilobite_sim.state_view import BookStateView, MarketStateView


Snapshot = tuple[tuple[str, int, int | None], ...]
BackendMode = Literal["auto", "cython", "python"]


class BackendUnavailableError(RuntimeError):
    """Raised when a requested replay backend cannot be constructed."""


class ReplayEngineBackend(Protocol):
    """Minimal backend contract shared by Python and compiled engines."""

    def apply_market_event(self, event: MarketEvent) -> list[FillEvent]:
        """Apply a public market-data event and return any fills."""

    def apply_event(self, event: MarketEvent | Event) -> list[FillEvent]:
        """Apply a canonical or generic event and return any fills."""

    def apply_order_action(self, action: OrderAction) -> list[FillEvent]:
        """Apply one of our order actions and return any immediate fills."""

    def snapshot(self, side: Side, price: int) -> Snapshot:
        """Return a normalized snapshot for one price level."""

    def best_bid(self) -> int | None:
        """Return current best bid price."""

    def best_ask(self) -> int | None:
        """Return current best ask price."""

    def view(self) -> MarketStateView:
        """Return read-only strategy-facing state."""


BackendSpec: TypeAlias = BackendMode | ReplayEngineBackend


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

    def apply_event(self, event: MarketEvent | Event) -> list[FillEvent]:
        if isinstance(event, Event):
            market_event = market_event_from_generic(event)
            if market_event is None:
                return []
            return self.apply_market_event(market_event)
        return self.apply_market_event(event)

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

    def best_bid(self) -> int | None:
        return self.book.best_bid()

    def best_ask(self) -> int | None:
        return self.book.best_ask()

    def view(self) -> MarketStateView:
        return BookStateView(self.book)


def create_replay_engine(
    backend: BackendSpec = "auto",
    config: QueueConfig | None = None,
) -> ReplayEngineBackend:
    """Create a replay backend, preferring typed Cython in auto mode."""

    if not isinstance(backend, str):
        return backend
    if backend == "python":
        return PythonReplayEngine(config)
    if backend == "auto":
        try:
            return _create_cython_replay_engine(config)
        except ImportError:
            return PythonReplayEngine(config)
    if backend == "cython":
        try:
            return _create_cython_replay_engine(config)
        except ImportError as exc:
            raise BackendUnavailableError(
                "Cython replay backend requested but not available. "
                "Build it with scripts/build_cython.sh or use backend='auto' "
                "for Python fallback."
            ) from exc
    raise ValueError(
        "unsupported replay backend: "
        f"{backend!r}; expected 'auto', 'cython', 'python', or backend instance"
    )


def _create_cython_replay_engine(
    config: QueueConfig | None,
) -> ReplayEngineBackend:
    module = import_module("trilobite_sim_cython.queue_backend")
    engine_cls = module.CythonTypedReplayEngine
    return cast(ReplayEngineBackend, engine_cls(config))
