"""Minimal market replay simulator example."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trilobite_sim.book import MarketReplayBook, QueueConfig
from trilobite_sim.events import BookLevelEvent, Side, TradeEvent
from trilobite_sim.replay import run_replay
from trilobite_sim.strategy import OneShotLimitStrategy


def main() -> None:
    book = MarketReplayBook(
        QueueConfig(
            placement_ahead_fraction=0.5,
            optimistic_cancel_probability=0.0,
        )
    )
    strategy = OneShotLimitStrategy(
        order_id=1,
        side=Side.BID,
        price=100,
        qty=3,
    )

    events = [
        BookLevelEvent(ts_ns=1, side=Side.BID, price=100, qty=10),
        TradeEvent(ts_ns=2, taker_side=Side.ASK, price=100, qty=7),
    ]
    result = run_replay(events, book=book, strategy=strategy)

    print("actions")
    for action in result.actions:
        print(
            f"limit order_id={action.order_id} side={action.side.value} "
            f"price={action.price} qty={action.qty} ts_ns={action.ts_ns}"
        )

    print("fills")
    for fill in result.fills:
        print(
            f"fill order_id={fill.order_id} side={fill.side.value} "
            f"price={fill.price} qty={fill.qty} maker={fill.maker} "
            f"ts_ns={fill.ts_ns}"
        )

    print("final_bid_queue")
    for owner, qty, order_id in book.snapshot(Side.BID, 100):
        print(f"{owner} qty={qty} order_id={order_id}")


if __name__ == "__main__":
    main()
