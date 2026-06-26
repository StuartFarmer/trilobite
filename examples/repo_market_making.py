"""Longer market-making replay using the repository sample data."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "examples" / "data"
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trilobite.adapters import iter_order_book_file, iter_trade_file
from trilobite.config import QueueConfig
from trilobite.engine import ReplayEngineBackend, create_replay_engine
from trilobite.events import (
    BookLevelEvent,
    Event,
    LimitOrderAction,
    MarketEvent,
    Side,
    TradeEvent,
)
from trilobite.merge import merge_market_streams
from trilobite.outputs import SimulationOutput
from trilobite.replay import run_strategy_loop


SYMBOL = "BTCUSDT"


@dataclass(frozen=True, slots=True)
class MarketMakingRun:
    strategy: "TradeFollowingMarketMaker"
    engine: ReplayEngineBackend
    output: SimulationOutput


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
    root: Path = DATA_ROOT,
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


def build_repo_strategy_events(*, root: Path = DATA_ROOT) -> tuple[Event, ...]:
    book_events, trade_events = load_repo_market_events(root=root)
    return tuple(
        generic_event_from_market_event(event)
        for event in merge_market_streams(book_events, trade_events)
    )


def run_repo_market_making_simulation(
    *,
    root: Path = DATA_ROOT,
    quote_qty: int = 1_000,
    max_orders: int = 192,
    placement_ahead_fraction: float = 0.0,
) -> MarketMakingRun:
    events = build_repo_strategy_events(root=root)
    strategy = TradeFollowingMarketMaker(
        quote_qty=quote_qty,
        max_orders=max_orders,
    )
    engine = create_replay_engine(
        "auto",
        QueueConfig(
            placement_ahead_fraction=placement_ahead_fraction,
            optimistic_cancel_probability=0.0,
        ),
    )
    output = run_strategy_loop(events, strategy=strategy, engine=engine)
    return MarketMakingRun(
        strategy=strategy,
        engine=engine,
        output=output,
    )


def main() -> None:
    run = run_repo_market_making_simulation()
    fill_count = sum(1 for response in run.output.responses if response.type == "fill")
    print(
        {
            "book_events": run.strategy.book_events_seen,
            "trade_events": run.strategy.trade_events_seen,
            "actions": len(run.output.actions),
            "responses": len(run.output.responses),
            "fills": fill_count,
        }
    )


if __name__ == "__main__":
    main()
