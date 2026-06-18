"""Minimal market replay simulator example."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CYTHON = ROOT / "cython"
for path in (SRC, CYTHON):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from trilobite_sim.config import QueueConfig
from trilobite_sim.engine import create_replay_engine
from trilobite_sim.events import BookLevelEvent, Side, TradeEvent
from trilobite_sim.replay import run_replay
from trilobite_sim.strategy import OneShotLimitStrategy


def main() -> None:
    engine = create_replay_engine(
        "cython",
        QueueConfig(
            placement_ahead_fraction=0.5,
            optimistic_cancel_probability=0.0,
        ),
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
    result = run_replay(events, engine=engine, strategy=strategy)

    print("actions")
    for action in result.actions:
        print(
            f"{action.type} ts_ns={action.ts_ns} trigger={action.trigger} "
            f"payload={action.payload}"
        )

    print("responses")
    for response in result.responses:
        print(
            f"{response.type} ts_ns={response.ts_ns} payload={response.payload}"
        )

    print("final_bid_queue")
    for owner, qty, order_id in engine.snapshot(Side.BID, 100):
        print(f"{owner} qty={qty} order_id={order_id}")


if __name__ == "__main__":
    main()
