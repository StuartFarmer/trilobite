"""Longer market-making replay using the repository sample data."""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trilobite_sim.adapters import iter_order_book_file, iter_trade_file
from trilobite_sim.book import QueueConfig
from trilobite_sim.engine import PythonReplayEngine
from trilobite_sim.events import (
    BookLevelEvent,
    Event,
    FillEvent,
    LimitOrderAction,
    MarketEvent,
    Side,
    TradeEvent,
)
from trilobite_sim.merge import merge_market_streams
from trilobite_sim.replay import ReplayResult, run_strategy_loop


SYMBOL = "BTCUSDT"


@dataclass(frozen=True, slots=True)
class FillAccounting:
    position: int
    cash_ticks: int
    buy_qty: int
    sell_qty: int
    maker_fill_count: int
    total_fill_qty: int


@dataclass(frozen=True, slots=True)
class MarketMakingSummary:
    event_count: int
    book_event_count: int
    trade_event_count: int
    action_count: int
    fill_count: int
    maker_fill_count: int
    total_fill_qty: int
    position: int
    cash_ticks: int
    buy_qty: int
    sell_qty: int
    top_fill_prices: tuple[tuple[tuple[str, int], int], ...]


@dataclass(frozen=True, slots=True)
class MarketMakingRun:
    events: tuple[Event, ...]
    strategy: "TradeFollowingMarketMaker"
    engine: PythonReplayEngine
    result: ReplayResult
    accounting: FillAccounting
    summary: MarketMakingSummary


class TradeFollowingMarketMaker:
    """Post resting liquidity at observed trade prices.

    The sample trade tape precedes the sample order-book window. The integration
    run aligns the trade tape into the book window, then this strategy joins the
    side future prints can hit: sells cause a bid quote, buys cause an ask quote.
    """

    def __init__(self, *, quote_qty: int, max_orders: int) -> None:
        self.quote_qty = quote_qty
        self.max_orders = max_orders
        self.next_order_id = 1
        self.book_events_seen = 0
        self.trade_events_seen = 0
        self.start_quotes: tuple[int | None, int | None] | None = None
        self.stop_quotes: tuple[int | None, int | None] | None = None

    def on_start(self, state) -> None:
        self.start_quotes = (state.best_bid(), state.best_ask())

    def on_event(self, event: Event, state):
        if event.type == "book_level":
            self.book_events_seen += 1
            return None
        if event.type != "trade":
            return None

        self.trade_events_seen += 1
        if self.next_order_id > self.max_orders:
            return None
        if state.best_bid() is None or state.best_ask() is None:
            return None

        taker_side = event.payload["taker_side"]
        resting_side = Side.BID if taker_side == "ask" else Side.ASK
        order_id = self.next_order_id
        self.next_order_id += 1
        return LimitOrderAction(
            ts_ns=event.ts_ns,
            order_id=order_id,
            side=resting_side,
            price=event.payload["price"],
            qty=self.quote_qty,
        )

    def on_stop(self, state) -> None:
        self.stop_quotes = (state.best_bid(), state.best_ask())


def load_repo_market_events(
    *,
    root: Path = ROOT,
    align_trades_to_book: bool = True,
) -> tuple[list[BookLevelEvent], list[TradeEvent]]:
    book_events = list(iter_order_book_file(root / "order_book_example.jsonl"))
    trade_events = list(iter_trade_file(root / "trades_example.csv"))
    if not align_trades_to_book or not book_events or not trade_events:
        return book_events, trade_events

    offset_ns = min(event.ts_ns for event in book_events) - min(
        event.ts_ns for event in trade_events
    )
    offset_ns += 1_000_000
    aligned_trades = [
        TradeEvent(
            ts_ns=event.ts_ns + offset_ns,
            taker_side=event.taker_side,
            price=event.price,
            qty=event.qty,
            trade_id=event.trade_id,
            seq=event.seq,
        )
        for event in trade_events
    ]
    return book_events, aligned_trades


def generic_event_from_market_event(event: MarketEvent) -> Event:
    if isinstance(event, BookLevelEvent):
        return Event(
            ts_ns=event.ts_ns,
            type="book_level",
            payload={
                "side": event.side.value,
                "price": event.price,
                "qty": event.qty,
                "action": event.action.value,
            },
            symbol=SYMBOL,
            source="repo_order_book",
            seq=event.seq,
        )
    if isinstance(event, TradeEvent):
        return Event(
            ts_ns=event.ts_ns,
            type="trade",
            payload={
                "taker_side": event.taker_side.value,
                "price": event.price,
                "qty": event.qty,
                "trade_id": event.trade_id,
            },
            symbol=SYMBOL,
            source="repo_trades_aligned",
            seq=event.seq,
        )
    raise TypeError(f"unsupported market event: {event!r}")


def build_repo_strategy_events(*, root: Path = ROOT) -> tuple[Event, ...]:
    book_events, trade_events = load_repo_market_events(root=root)
    return tuple(
        generic_event_from_market_event(event)
        for event in merge_market_streams(book_events, trade_events)
    )


def account_from_fills(fills: list[FillEvent]) -> FillAccounting:
    position = 0
    cash_ticks = 0
    buy_qty = 0
    sell_qty = 0
    for fill in fills:
        if fill.side is Side.BID:
            position += fill.qty
            buy_qty += fill.qty
            cash_ticks -= fill.price * fill.qty
        else:
            position -= fill.qty
            sell_qty += fill.qty
            cash_ticks += fill.price * fill.qty
    return FillAccounting(
        position=position,
        cash_ticks=cash_ticks,
        buy_qty=buy_qty,
        sell_qty=sell_qty,
        maker_fill_count=sum(1 for fill in fills if fill.maker),
        total_fill_qty=sum(fill.qty for fill in fills),
    )


def summarize_run(
    *,
    events: tuple[Event, ...],
    strategy: TradeFollowingMarketMaker,
    result: ReplayResult,
    accounting: FillAccounting,
) -> MarketMakingSummary:
    fill_prices = Counter((fill.side.value, fill.price) for fill in result.fills)
    return MarketMakingSummary(
        event_count=len(events),
        book_event_count=strategy.book_events_seen,
        trade_event_count=strategy.trade_events_seen,
        action_count=len(result.actions),
        fill_count=len(result.fills),
        maker_fill_count=accounting.maker_fill_count,
        total_fill_qty=accounting.total_fill_qty,
        position=accounting.position,
        cash_ticks=accounting.cash_ticks,
        buy_qty=accounting.buy_qty,
        sell_qty=accounting.sell_qty,
        top_fill_prices=tuple(fill_prices.most_common(8)),
    )


def run_repo_market_making_simulation(
    *,
    root: Path = ROOT,
    quote_qty: int = 1_000,
    max_orders: int = 192,
    placement_ahead_fraction: float = 0.0,
) -> MarketMakingRun:
    events = build_repo_strategy_events(root=root)
    strategy = TradeFollowingMarketMaker(
        quote_qty=quote_qty,
        max_orders=max_orders,
    )
    engine = PythonReplayEngine(
        QueueConfig(
            placement_ahead_fraction=placement_ahead_fraction,
            optimistic_cancel_probability=0.0,
        )
    )
    result = run_strategy_loop(events, strategy=strategy, engine=engine)
    accounting = account_from_fills(result.fills)
    summary = summarize_run(
        events=events,
        strategy=strategy,
        result=result,
        accounting=accounting,
    )
    return MarketMakingRun(
        events=events,
        strategy=strategy,
        engine=engine,
        result=result,
        accounting=accounting,
        summary=summary,
    )


def main() -> None:
    run = run_repo_market_making_simulation()
    print(run.summary)


if __name__ == "__main__":
    main()
